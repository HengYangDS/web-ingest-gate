import json
import tempfile
import unittest
from pathlib import Path

from web_ingestion import ExtractedPage, HttpFetch, IngestionError, IngestionRequest
from web_ingestion.controller import IngestionController
from web_ingestion.policy import RobotsDecision
from web_ingestion.schema import validate_named
from web_ingestion.tdm import TdmSource


def PUBLIC_RESOLVER(_host):
    return ["93.184.216.34"]


class _FakeHttpClient:
    def __init__(self, *, tdm_text="[]"):
        self.calls = []
        self.tdm_text = tdm_text
        self.robots = RobotsDecision(True, "robots_allowed", None, "c" * 64)
        self.response = HttpFetch(
            requested_url="https://example.com/",
            final_url="https://example.com/final",
            status_code=200,
            headers={"Content-Type": "text/html"},
            body=b"<html><body>Useful fixture body with sufficient quality.</body></html>",
            redirect_chain=("https://example.com/", "https://example.com/final"),
        )

    def fetch_robots(self, url: str, *, timeout_seconds: float):
        self.calls.append(("robots", url))
        return self.robots

    def fetch_tdm(self, url: str, *, timeout_seconds: float):
        self.calls.append(("tdm", url))
        return TdmSource(self.tdm_text, "e" * 64)

    def fetch(self, url: str, *, timeout_seconds: float, max_bytes: int, robot_check=None):
        self.calls.append(("fetch", url))
        if robot_check is not None and self.response.final_url != url:
            robot_check(self.response.final_url, timeout_seconds)
        return self.response


def _workloads(*, mode="static", purpose="validate the controlled static route"):
    return _workloads_for("https://example.com/", mode=mode, purpose=purpose)


def _workloads_for(url, *, mode="static", purpose="validate the controlled static route"):
    return {
        "fixture-workload": {
            "id": "fixture-workload",
            "url": url,
            "purpose": purpose,
            "mode": mode,
            "max_pages": 1,
            "timeout_seconds": 30,
        }
    }


class TdmRefusalReceiptTests(unittest.TestCase):
    def _controller(self, http_client=None, **options):
        return IngestionController(
            http_client=http_client or _FakeHttpClient(),
            static_extractor=lambda _: "Useful fixture body with sufficient quality.",
            workloads=options.pop("workloads", _workloads()),
            resolver=PUBLIC_RESOLVER,
            **options,
        )

    def _request(self, **overrides):
        values = {
            "url": "https://example.com/",
            "purpose": "validate the controlled static route",
            "mode": "static",
            "max_pages": 1,
            "timeout_seconds": 30,
        }
        values.update(overrides)
        return IngestionRequest(**values)

    def _refusals(self, root: Path):
        directory = root / "refusals"
        if not directory.exists():
            return []
        return [
            json.loads(path.read_text(encoding="utf-8"))
            for path in sorted(directory.glob("*.json"))
        ]

    def test_tdm_file_reservation_refuses_when_no_response_value_supersedes_it(self):
        client = _FakeHttpClient(tdm_text=json.dumps([{"location": "/", "tdm-reservation": 1}]))
        controller = self._controller(http_client=client)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "tdm_reserved:file"):
                controller.ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
            staged = list((root / "staging").glob("*.json")) if (root / "staging").exists() else []
        self.assertEqual(validate_named(refusals[0], "refusal-receipt"), [])
        self.assertEqual(
            client.calls,
            [
                ("robots", "https://example.com/"),
                ("tdm", "https://example.com/"),
                ("fetch", "https://example.com/"),
                ("robots", "https://example.com/final"),
            ],
        )
        self.assertEqual(refusals[0]["stage"], "tdm")
        self.assertEqual(refusals[0]["reason"], "tdm_reserved:file")
        self.assertEqual(len(refusals[0]["signature"]), 128)
        self.assertEqual(staged, [])

    def test_response_header_or_meta_zero_supersedes_a_file_reservation(self):
        for headers, body, source in (
            ({"Content-Type": "text/html", "tdm-reservation": "0"}, b"<html></html>", "header"),
            (
                {"Content-Type": "text/html"},
                b'<meta name="tdm-reservation" content="0">',
                "meta",
            ),
        ):
            client = _FakeHttpClient(tdm_text=json.dumps([{"location": "/", "tdm-reservation": 1}]))
            client.response = HttpFetch(
                requested_url="https://example.com/",
                final_url="https://example.com/final",
                status_code=200,
                headers=headers,
                body=body,
                redirect_chain=("https://example.com/", "https://example.com/final"),
            )
            controller = self._controller(http_client=client)
            with tempfile.TemporaryDirectory() as directory:
                outcome = controller.ingest(self._request(), stage_root=Path(directory))
                receipt = json.loads(outcome.stage_receipt.read_text(encoding="utf-8"))
            self.assertEqual(
                receipt["tdm_reservation"],
                {"value": "0", "source": source, "decision": "allowed"},
            )

    def test_meta_one_supersedes_a_header_zero_and_refuses(self):
        client = _FakeHttpClient()
        client.response = HttpFetch(
            requested_url="https://example.com/",
            final_url="https://example.com/final",
            status_code=200,
            headers={"Content-Type": "text/html", "tdm-reservation": "0"},
            body=b'<html><head><meta name="tdm-reservation" content="1"></head></html>',
            redirect_chain=("https://example.com/", "https://example.com/final"),
        )
        controller = self._controller(http_client=client)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "tdm_reserved:meta"):
                controller.ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(refusals[0]["stage"], "tdm")
        self.assertEqual(refusals[0]["reason"], "tdm_reserved:meta")

    def test_a_redirect_hop_header_and_the_final_url_path_are_evaluated(self):
        client = _FakeHttpClient()
        client.response = HttpFetch(
            requested_url="https://example.com/start",
            final_url="https://example.com/other/page",
            status_code=200,
            headers={"Content-Type": "text/html"},
            body=b"<html></html>",
            redirect_chain=("https://example.com/start", "https://example.com/other/page"),
            hop_headers=(
                {"Location": "/other/page", "tdm-reservation": "1"},
                {"Content-Type": "text/html"},
            ),
        )
        controller = self._controller(
            http_client=client,
            workloads=_workloads_for("https://example.com/start"),
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "tdm_reserved:header"):
                controller.ingest(self._request(url="https://example.com/start"), stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(refusals[0]["reason"], "tdm_reserved:header")

        file_client = _FakeHttpClient(
            tdm_text=json.dumps([{"location": "/reserved/", "tdm-reservation": 1}])
        )
        file_client.response = HttpFetch(
            requested_url="https://example.com/start",
            final_url="https://example.com/reserved/page",
            status_code=200,
            headers={"Content-Type": "text/html"},
            body=b"<html></html>",
            redirect_chain=("https://example.com/start", "https://example.com/reserved/page"),
            hop_headers=({"Location": "/reserved/page"}, {"Content-Type": "text/html"}),
        )
        controller = self._controller(
            http_client=file_client,
            workloads=_workloads_for("https://example.com/start"),
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "tdm_reserved:file"):
                controller.ingest(self._request(url="https://example.com/start"), stage_root=root)

    def test_a_declaration_that_does_not_respect_reservation_skips_the_tdm_fetch(self):
        from unittest import mock

        class TdmUnavailable(_FakeHttpClient):
            def fetch_tdm(self, url: str, *, timeout_seconds: float):
                raise IngestionError("tdm_unavailable:http_status:503")

        with mock.patch(
            "web_ingestion.declarations.tdm", return_value={"respect_reservation": False}
        ):
            controller = self._controller(http_client=TdmUnavailable())
            with tempfile.TemporaryDirectory() as directory:
                outcome = controller.ingest(self._request(), stage_root=Path(directory))
                receipt = json.loads(outcome.stage_receipt.read_text(encoding="utf-8"))
        self.assertEqual(receipt["tdm_reservation"]["decision"], "allowed")

    def test_tdm_header_and_meta_reservations_refuse_after_the_page_fetch(self):
        for headers, body, source in (
            ({"Content-Type": "text/html", "TDM-Reservation": "1"}, b"<html></html>", "header"),
            (
                {"Content-Type": "text/html"},
                b'<html><head><meta name="tdm-reservation" content="1"></head></html>',
                "meta",
            ),
        ):
            client = _FakeHttpClient()
            client.response = HttpFetch(
                requested_url="https://example.com/",
                final_url="https://example.com/final",
                status_code=200,
                headers=headers,
                body=body,
                redirect_chain=("https://example.com/", "https://example.com/final"),
            )
            controller = self._controller(http_client=client)
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with self.assertRaisesRegex(IngestionError, f"tdm_reserved:{source}"):
                    controller.ingest(self._request(), stage_root=root)
                refusals = self._refusals(root)
                staging = root / "staging"
                staged = list(staging.glob("*.json")) if staging.exists() else []
            self.assertEqual(validate_named(refusals[0], "refusal-receipt"), [])
            self.assertEqual(refusals[0]["stage"], "tdm")
            self.assertEqual(refusals[0]["reason"], f"tdm_reserved:{source}")
            self.assertEqual(staged, [])
            self.assertIn(("fetch", "https://example.com/"), client.calls)

    def test_tdm_unavailable_file_refuses_under_tdm(self):
        class TdmUnavailable(_FakeHttpClient):
            def fetch_tdm(self, url: str, *, timeout_seconds: float):
                self.calls.append(("tdm", url))
                raise IngestionError("tdm_unavailable:http_status:500")

        client = TdmUnavailable()
        controller = self._controller(http_client=client)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "tdm_unavailable:http_status:500"):
                controller.ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(refusals[0]["stage"], "tdm")
        self.assertNotIn(("fetch", "https://example.com/"), client.calls)

    def test_a_page_refused_by_tdm_reservation_leaves_a_page_refusal_receipt(self):
        from web_ingestion import ExtractedPage

        class PageTdmRefused(_FakeHttpClient):
            def fetch_tdm(self, url: str, *, timeout_seconds: float):
                self.calls.append(("tdm", url))
                if url.rstrip("/") == "https://example.com/blocked":
                    rules = json.dumps([{"location": "/blocked", "tdm-reservation": 1}])
                    return TdmSource(rules, "e" * 64)
                return TdmSource(self.tdm_text, "e" * 64)

        purpose = "validate page tdm refusal"
        controller = self._controller(
            http_client=PageTdmRefused(),
            workloads=_workloads(mode="browser", purpose=purpose),
            browser_handler=lambda _: [
                ExtractedPage("blocked body", "Blocked", "https://example.com/blocked")
            ],
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "no_page_admitted"):
                controller.ingest(self._request(mode="browser", purpose=purpose), stage_root=root)
            refusals = self._refusals(root)
            staged = list((root / "staging").glob("*.json")) if (root / "staging").exists() else []
        self.assertEqual(staged, [])
        page_refusal = next(refusal for refusal in refusals if refusal["stage"] == "page_tdm")
        self.assertEqual(page_refusal["reason"], "tdm_reserved:file")
        self.assertEqual(page_refusal["page_url"], "https://example.com/blocked")

    def _timed_page_client(self, clock, slow_url, slow_seconds):
        class TimedClient(_FakeHttpClient):
            def __init__(self):
                super().__init__()
                self.timeouts = []

            def fetch_robots(self, url: str, *, timeout_seconds: float):
                self.timeouts.append(("robots", url, timeout_seconds))
                self.calls.append(("robots", url))
                if url == slow_url:
                    clock.now += slow_seconds
                return self.robots

            def fetch_tdm(self, url: str, *, timeout_seconds: float):
                self.timeouts.append(("tdm", url, timeout_seconds))
                self.calls.append(("tdm", url))
                if timeout_seconds <= 0:
                    raise IngestionError("tdm_unavailable:request_timeout")
                return TdmSource(self.tdm_text, "e" * 64)

        return TimedClient()

    def test_page_robots_and_tdm_checks_share_one_page_deadline(self):
        class Clock:
            now = 0.0

        clock = Clock()
        client = self._timed_page_client(clock, "https://example.com/one", 2.0)
        purpose = "validate page deadline"
        workloads = _workloads(mode="crawl", purpose=purpose)
        workloads["fixture-workload"]["max_pages"] = 2
        controller = self._controller(
            http_client=client,
            workloads=workloads,
            browser_handler=lambda _: [
                ExtractedPage("first body", "One", "https://example.com/one"),
                ExtractedPage("second body", "Two", "https://example.com/two"),
            ],
            clock=lambda: clock.now,
        )
        with tempfile.TemporaryDirectory() as directory:
            outcome = controller.ingest(
                self._request(mode="crawl", purpose=purpose, max_pages=2, timeout_seconds=12),
                stage_root=Path(directory),
            )
        timeouts = {
            (kind, url): timeout
            for kind, url, timeout in client.timeouts
            if url in ("https://example.com/one", "https://example.com/two")
        }
        self.assertEqual(timeouts[("robots", "https://example.com/one")], 12.0)
        self.assertEqual(timeouts[("tdm", "https://example.com/one")], 10.0)
        self.assertEqual(timeouts[("robots", "https://example.com/two")], 12.0)
        self.assertEqual(timeouts[("tdm", "https://example.com/two")], 12.0)
        self.assertEqual(len(outcome.stage_receipts), 2)

    def test_page_robots_exhausting_the_page_deadline_refuses_page_tdm(self):
        class Clock:
            now = 0.0

        clock = Clock()
        client = self._timed_page_client(clock, "https://example.com/one", 30.0)
        purpose = "validate page deadline refusal"
        workloads = _workloads(mode="crawl", purpose=purpose)
        workloads["fixture-workload"]["max_pages"] = 2
        controller = self._controller(
            http_client=client,
            workloads=workloads,
            browser_handler=lambda _: [
                ExtractedPage("first body", "One", "https://example.com/one"),
                ExtractedPage("second body", "Two", "https://example.com/two"),
            ],
            clock=lambda: clock.now,
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outcome = controller.ingest(
                self._request(mode="crawl", purpose=purpose, max_pages=2), stage_root=root
            )
            refusals = self._refusals(root)
        page_refusal = next(refusal for refusal in refusals if refusal["stage"] == "page_tdm")
        self.assertEqual(page_refusal["reason"], "tdm_unavailable:request_timeout")
        self.assertEqual(page_refusal["page_url"], "https://example.com/one")
        self.assertEqual(len(outcome.stage_receipts), 1)
        self.assertIn(
            ("tdm", "https://example.com/one", 0.0),
            client.timeouts,
        )


if __name__ == "__main__":
    unittest.main()
