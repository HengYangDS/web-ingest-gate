import json
import tempfile
import unittest
from pathlib import Path


class _FakeHttpClient:
    def __init__(self, *, robots_allowed=True, content_type="text/html"):
        from web_ingestion import HttpFetch
        from web_ingestion.policy import RobotsDecision

        self.calls = []
        self.tdm_text = "[]"
        self.robots = RobotsDecision(
            robots_allowed,
            "robots_allowed" if robots_allowed else "robots_disallow",
            None,
            "c" * 64,
        )
        self.response = HttpFetch(
            requested_url="https://example.com/",
            final_url="https://example.com/final",
            status_code=200,
            headers={"Content-Type": content_type},
            body=(
                b"<html><title>Fixture</title>"
                b"<body>Useful fixture body with sufficient quality.</body></html>"
            ),
            redirect_chain=("https://example.com/", "https://example.com/final"),
        )

    def fetch_robots(self, url: str, *, timeout_seconds: float):
        self.calls.append(("robots", url))
        return self.robots

    def fetch_tdm(self, url: str, *, timeout_seconds: float):
        from web_ingestion.tdm import TdmSource

        self.calls.append(("tdm", url))
        return TdmSource(self.tdm_text, "e" * 64)

    def fetch(self, url: str, *, timeout_seconds: float, max_bytes: int, robot_check=None):
        self.calls.append(("fetch", url))
        if robot_check is not None and self.response.final_url != url:
            robot_check(self.response.final_url, timeout_seconds)
        return self.response


def _workloads(
    *,
    url: str = "https://example.com/",
    purpose: str = "validate the controlled static route",
    mode: str = "static",
    max_pages: int = 1,
    timeout_seconds: int = 30,
):
    return {
        "fixture-workload": {
            "id": "fixture-workload",
            "url": url,
            "purpose": purpose,
            "mode": mode,
            "max_pages": max_pages,
            "timeout_seconds": timeout_seconds,
        }
    }


def PUBLIC_RESOLVER(host):
    return ["93.184.216.34"]


class RefusalReceiptTests(unittest.TestCase):
    def _request(self, **overrides):
        from web_ingestion import IngestionRequest

        values = {
            "url": "https://example.com/",
            "purpose": "validate the controlled static route",
            "mode": "static",
            "max_pages": 1,
            "timeout_seconds": 30,
        }
        values.update(overrides)
        return IngestionRequest(**values)

    def _controller(self, http_client=None, **options):
        from web_ingestion import IngestionController

        return IngestionController(
            http_client=http_client or _FakeHttpClient(),
            static_extractor=lambda _: "Useful fixture body with sufficient quality.",
            workloads=options.pop("workloads", _workloads()),
            resolver=PUBLIC_RESOLVER,
            **options,
        )

    def _refusals(self, root: Path):
        directory = root / "refusals"
        if not directory.exists():
            return []
        return [
            json.loads(path.read_text(encoding="utf-8"))
            for path in sorted(directory.glob("*.json"))
        ]

    def test_unlisted_request_is_refused_with_a_refusal_receipt(self):
        from web_ingestion import IngestionError

        controller = self._controller()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "workload_not_authorized"):
                controller.ingest(self._request(purpose="an unlisted purpose"), stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(len(refusals), 1)
        self.assertEqual(refusals[0]["stage"], "allowlist")
        self.assertEqual(refusals[0]["reason"], "workload_not_authorized")
        self.assertEqual(refusals[0]["requested_url"], "https://example.com/")
        self.assertEqual(len(refusals[0]["requested_url_sha256"]), 64)
        self.assertEqual(len(refusals[0]["signature"]), 128)

    def test_credentialed_request_refusal_persists_no_credential_or_private_target(self):
        import hashlib

        from web_ingestion import IngestionError

        controller = self._controller()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "embedded_credentials"):
                controller.ingest(
                    self._request(url="https://user:s3cret@example.com/"), stage_root=root
                )
            refusals = self._refusals(root)
            raw = json.dumps(refusals)
        self.assertEqual(refusals[0]["stage"], "target")
        self.assertNotIn("requested_url", refusals[0])
        self.assertNotIn("s3cret", raw)
        self.assertNotIn("user", raw)
        self.assertEqual(
            refusals[0]["requested_url_sha256"],
            hashlib.sha256(b"https://user:s3cret@example.com/").hexdigest(),
        )

    def test_private_target_refusal_keeps_no_private_target_value(self):
        import hashlib

        from web_ingestion import IngestionError

        controller = self._controller()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "blocked_ip"):
                controller.ingest(self._request(url="http://127.0.0.1/private"), stage_root=root)
            refusals = self._refusals(root)
            raw = json.dumps(refusals)
        self.assertEqual(refusals[0]["stage"], "target")
        self.assertNotIn("requested_url", refusals[0])
        self.assertNotIn("127.0.0.1", raw)
        self.assertEqual(
            refusals[0]["requested_url_sha256"],
            hashlib.sha256(b"http://127.0.0.1/private").hexdigest(),
        )

    def test_transport_extraction_and_budget_refusals_leave_receipts(self):
        from web_ingestion import ExtractedPage, IngestionController, IngestionError

        class FailingFetch(_FakeHttpClient):
            def fetch(self, url: str, *, timeout_seconds: float, max_bytes: int, robot_check=None):
                raise IngestionError("http_status:500")

        class FailingExtractor:
            def __call__(self, _body: bytes) -> str:
                raise IngestionError("static_extraction_empty")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            transport = IngestionController(
                http_client=FailingFetch(),
                static_extractor=lambda _: "unused",
                workloads=_workloads(),
                resolver=PUBLIC_RESOLVER,
            )
            with self.assertRaisesRegex(IngestionError, "http_status:500"):
                transport.ingest(self._request(), stage_root=root)
            extraction = IngestionController(
                http_client=_FakeHttpClient(),
                static_extractor=FailingExtractor(),
                workloads=_workloads(),
                resolver=PUBLIC_RESOLVER,
            )
            with self.assertRaisesRegex(IngestionError, "static_extraction_empty"):
                extraction.ingest(self._request(), stage_root=root)
            budget = self._controller(
                workloads=_workloads(
                    mode="browser", purpose="validate returned Firecrawl page budget"
                ),
                browser_handler=lambda _: [
                    ExtractedPage("first", "One", "https://example.com/one"),
                    ExtractedPage("second", "Two", "https://example.com/two"),
                ],
            )
            with self.assertRaisesRegex(IngestionError, "discovered_count_exceeds_page_budget"):
                budget.ingest(
                    self._request(
                        mode="browser", purpose="validate returned Firecrawl page budget"
                    ),
                    stage_root=root,
                )
            refusals = self._refusals(root)
        stages = [refusal["stage"] for refusal in refusals]
        self.assertEqual(stages.count("transport"), 1)
        self.assertEqual(stages.count("extraction"), 1)
        self.assertEqual(stages.count("budget"), 1)
        self.assertTrue(
            all(refusal["requested_url"] == "https://example.com/" for refusal in refusals)
        )

    def test_robots_denial_is_decided_before_the_page_and_leaves_a_refusal(self):
        from web_ingestion import IngestionError

        client = _FakeHttpClient(robots_allowed=False)
        controller = self._controller(http_client=client)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "robots_disallow"):
                controller.ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(client.calls, [("robots", "https://example.com/")])
        self.assertEqual(refusals[0]["stage"], "robots")
        self.assertEqual(refusals[0]["reason"], "robots_disallow")
        self.assertEqual(
            set(refusals[0]),
            {
                "refusal_id",
                "requested_url",
                "requested_url_sha256",
                "purpose",
                "mode",
                "stage",
                "reason",
                "decided_at",
                "policy_version",
                "workload_id",
                "issuer_key_id",
                "signature",
            },
        )

    def test_content_signal_no_is_decided_before_the_page_and_leaves_a_refusal(self):
        from web_ingestion import IngestionError
        from web_ingestion.policy import RobotsDecision

        class ContentSignalRefused(_FakeHttpClient):
            def __init__(self):
                super().__init__()
                self.robots = RobotsDecision(
                    True, "robots_allowed", None, "c" * 64, "ai-input", "no", False
                )

        client = ContentSignalRefused()
        controller = self._controller(http_client=client)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "content_signal_disallow:ai-input"):
                controller.ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        from web_ingestion.schema import validate_named

        self.assertEqual(validate_named(refusals[0], "refusal-receipt"), [])
        self.assertEqual(client.calls, [("robots", "https://example.com/")])
        self.assertEqual(refusals[0]["stage"], "content_signal")
        self.assertEqual(refusals[0]["reason"], "content_signal_disallow:ai-input")
        self.assertEqual(len(refusals[0]["signature"]), 128)

    def test_robots_disallow_takes_precedence_over_a_refused_content_signal(self):
        from web_ingestion import IngestionError
        from web_ingestion.policy import RobotsDecision
        from web_ingestion.schema import validate_named

        class BothRefused(_FakeHttpClient):
            def __init__(self):
                super().__init__()
                self.robots = RobotsDecision(
                    False, "robots_disallow", None, "c" * 64, "ai-input", "no", False
                )

        client = BothRefused()
        controller = self._controller(http_client=client)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "robots_disallow"):
                controller.ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(refusals[0]["stage"], "robots")
        self.assertEqual(refusals[0]["reason"], "robots_disallow")
        self.assertEqual(validate_named(refusals[0], "refusal-receipt"), [])

    def test_unapproved_content_type_fails_closed_with_a_refusal(self):
        from web_ingestion import IngestionController, IngestionError

        client = _FakeHttpClient(content_type="application/octet-stream")
        controller = IngestionController(
            http_client=client,
            static_extractor=lambda _: "unused",
            workloads=_workloads(),
            resolver=PUBLIC_RESOLVER,
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "content_type"):
                controller.ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(refusals[0]["stage"], "content_type")

    def test_firecrawl_private_page_is_refused_and_leaves_no_receipt(self):
        import hashlib

        from web_ingestion import ExtractedPage, IngestionError

        controller = self._controller(
            workloads=_workloads(
                mode="browser", purpose="validate returned Firecrawl source target"
            ),
            browser_handler=lambda _: [
                ExtractedPage("fixture content", "Fixture", "http://127.0.0.1/private")
            ],
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "no_page_admitted"):
                controller.ingest(
                    self._request(
                        mode="browser", purpose="validate returned Firecrawl source target"
                    ),
                    stage_root=root,
                )
            refusals = self._refusals(root)
            staged = list((root / "staging").glob("*.json")) if (root / "staging").exists() else []
        self.assertEqual(staged, [])
        page_refusal = next(refusal for refusal in refusals if refusal["stage"] == "page_target")
        self.assertEqual(page_refusal["reason"], "firecrawl_result_target:blocked_ip")
        self.assertNotIn("page_url", page_refusal)
        self.assertEqual(
            page_refusal["page_url_sha256"],
            hashlib.sha256(b"http://127.0.0.1/private").hexdigest(),
        )
        self.assertNotIn("127.0.0.1", json.dumps(page_refusal))
        self.assertEqual([refusal["stage"] for refusal in refusals].count("page"), 1)

    def test_a_page_refused_by_robots_leaves_a_page_refusal_receipt(self):
        import hashlib

        from web_ingestion import ExtractedPage, IngestionError
        from web_ingestion.policy import RobotsDecision

        class PageRobotsDenied(_FakeHttpClient):
            def fetch_robots(self, url: str, *, timeout_seconds: float):
                self.calls.append(("robots", url))
                if url.rstrip("/") == "https://example.com/blocked":
                    return RobotsDecision(False, "robots_disallow", None, "d" * 64)
                return self.robots

        controller = self._controller(
            http_client=PageRobotsDenied(),
            workloads=_workloads(mode="browser", purpose="validate page robots refusal"),
            browser_handler=lambda _: [
                ExtractedPage("blocked body", "Blocked", "https://example.com/blocked")
            ],
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "no_page_admitted"):
                controller.ingest(
                    self._request(mode="browser", purpose="validate page robots refusal"),
                    stage_root=root,
                )
            refusals = self._refusals(root)
            staged = list((root / "staging").glob("*.json")) if (root / "staging").exists() else []
        self.assertEqual(staged, [])
        page_refusal = next(refusal for refusal in refusals if refusal["stage"] == "page_robots")
        self.assertEqual(page_refusal["reason"], "robots_disallow")
        self.assertEqual(page_refusal["page_url"], "https://example.com/blocked")
        self.assertEqual(
            page_refusal["page_url_sha256"],
            hashlib.sha256(b"https://example.com/blocked").hexdigest(),
        )

    def test_a_page_refused_by_content_signal_leaves_a_page_refusal_receipt(self):
        from web_ingestion import ExtractedPage, IngestionError
        from web_ingestion.policy import RobotsDecision

        class PageSignalRefused(_FakeHttpClient):
            def fetch_robots(self, url: str, *, timeout_seconds: float):
                self.calls.append(("robots", url))
                if url.rstrip("/") == "https://example.com/signal":
                    return RobotsDecision(
                        True, "robots_allowed", None, "d" * 64, "ai-input", "no", False
                    )
                return self.robots

        controller = self._controller(
            http_client=PageSignalRefused(),
            workloads=_workloads(mode="browser", purpose="validate page content signal refusal"),
            browser_handler=lambda _: [
                ExtractedPage("blocked body", "Blocked", "https://example.com/signal")
            ],
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "no_page_admitted"):
                controller.ingest(
                    self._request(mode="browser", purpose="validate page content signal refusal"),
                    stage_root=root,
                )
            refusals = self._refusals(root)
            staged = list((root / "staging").glob("*.json")) if (root / "staging").exists() else []
        self.assertEqual(staged, [])
        page_refusal = next(
            refusal for refusal in refusals if refusal["stage"] == "page_content_signal"
        )
        self.assertEqual(page_refusal["reason"], "content_signal_disallow:ai-input")
        self.assertEqual(page_refusal["page_url"], "https://example.com/signal")

    def test_missing_browser_handler_and_private_redirect_reasons_leave_safe_refusals(self):
        from web_ingestion import IngestionController, IngestionError

        class PrivateRedirect(_FakeHttpClient):
            def fetch(self, url: str, *, timeout_seconds: float, max_bytes: int, robot_check=None):
                self.calls.append(("fetch", url))
                raise IngestionError("blocked_ip:10.0.0.7")

        class PrivateRobots(_FakeHttpClient):
            def fetch_robots(self, url: str, *, timeout_seconds: float):
                self.calls.append(("robots", url))
                raise IngestionError("robots_unavailable:blocked_ip:10.0.0.7")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            handler = IngestionController(
                http_client=_FakeHttpClient(),
                static_extractor=lambda _: "unused",
                workloads=_workloads(mode="browser", purpose="validate missing handler refusal"),
                resolver=PUBLIC_RESOLVER,
            )
            with self.assertRaisesRegex(
                IngestionError, "browser_route_requires_controlled_firecrawl_handler"
            ):
                handler.ingest(
                    self._request(mode="browser", purpose="validate missing handler refusal"),
                    stage_root=root,
                )
            redirect = IngestionController(
                http_client=PrivateRedirect(),
                static_extractor=lambda _: "unused",
                workloads=_workloads(),
                resolver=PUBLIC_RESOLVER,
            )
            with self.assertRaisesRegex(IngestionError, "blocked_ip"):
                redirect.ingest(self._request(), stage_root=root)
            robots = IngestionController(
                http_client=PrivateRobots(),
                static_extractor=lambda _: "unused",
                workloads=_workloads(),
                resolver=PUBLIC_RESOLVER,
            )
            with self.assertRaisesRegex(IngestionError, "robots_unavailable"):
                robots.ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
            raw = json.dumps(refusals)
        stages = [refusal["stage"] for refusal in refusals]
        self.assertIn("handler", stages)
        self.assertIn("transport", stages)
        self.assertIn("robots", stages)
        self.assertNotIn("10.0.0.7", raw)

    def test_crawl_admits_each_page_and_records_a_refusal_for_a_denied_page(self):
        from web_ingestion import ExtractedPage

        controller = self._controller(
            workloads=_workloads(
                mode="crawl", max_pages=3, purpose="validate per-page crawl admission"
            ),
            browser_handler=lambda _: [
                ExtractedPage("first body", "One", "https://example.com/one"),
                ExtractedPage("denied body", "Private", "http://127.0.0.1/private"),
                ExtractedPage("third body", "Three", "https://example.com/three"),
            ],
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outcome = controller.ingest(
                self._request(
                    mode="crawl", max_pages=3, purpose="validate per-page crawl admission"
                ),
                stage_root=root,
            )
            records = [
                json.loads(path.read_text(encoding="utf-8")) for path in outcome.stage_receipts
            ]
            refusals = self._refusals(root)

        self.assertEqual(len(records), 2)
        self.assertEqual([record["page_index"] for record in records], [0, 2])
        self.assertEqual({record["request_id"] for record in records}, {outcome.request_id})
        self.assertEqual({record["pages_discovered"] for record in records}, {3})
        self.assertEqual({record["content_type"] for record in records}, {"text/markdown"})
        self.assertTrue(all(record["workload_id"] == "fixture-workload" for record in records))
        self.assertTrue(all("raw_body_sha256" not in record for record in records))
        self.assertNotIn("denied body", [record.get("final_url") for record in records])
        page_refusals = [refusal for refusal in refusals if refusal["stage"] == "page_target"]
        self.assertEqual(len(page_refusals), 1)
        self.assertNotIn("page_url", page_refusals[0])
        self.assertEqual(len(page_refusals[0]["page_url_sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
