import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from web_ingestion import IngestionError, IngestionRequest, RawHttpResponse, SafeHttpClient
from web_ingestion.controller import IngestionController
from web_ingestion.schema import validate_named

EMPTY_DIGEST = hashlib.sha256(b"").hexdigest()


def PUBLIC_RESOLVER(_host):
    return ["93.184.216.34"]


def _workloads():
    return {
        "fixture-workload": {
            "id": "fixture-workload",
            "url": "https://example.com/",
            "purpose": "validate the controlled static route",
            "mode": "static",
            "max_pages": 1,
            "timeout_seconds": 30,
        }
    }


class RobotsStatusTests(unittest.TestCase):
    def _request(self):
        return IngestionRequest(
            url="https://example.com/",
            purpose="validate the controlled static route",
            mode="static",
            max_pages=1,
            timeout_seconds=30,
        )

    def _robots_client(self, status):
        def transport(url, *, timeout_seconds, max_bytes):
            return RawHttpResponse(url, status, {"content-type": "text/plain"}, b"")

        return SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport)

    def _controller(self, transport):
        return IngestionController(
            http_client=SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport),
            static_extractor=lambda _: "Useful fixture body with sufficient quality.",
            workloads=_workloads(),
            resolver=PUBLIC_RESOLVER,
        )

    def _refusals(self, root: Path):
        directory = root / "refusals"
        if not directory.exists():
            return []
        return [
            json.loads(path.read_text(encoding="utf-8"))
            for path in sorted(directory.glob("*.json"))
        ]

    def test_4xx_robots_status_is_an_unavailable_file(self):
        for status in (400, 403, 410, 429):
            with self.subTest(status=status):
                decision = self._robots_client(status).fetch_robots(
                    "https://example.com/page", timeout_seconds=5
                )
                self.assertTrue(decision.allowed)
                self.assertEqual(decision.reason, "robots_allowed")
                self.assertEqual(decision.source_digest, EMPTY_DIGEST)
                self.assertIsNone(decision.crawl_delay_seconds)

    def test_5xx_robots_status_assumes_complete_disallow(self):
        for status in (500, 503, 599):
            with self.subTest(status=status):
                decision = self._robots_client(status).fetch_robots(
                    "https://example.com/page", timeout_seconds=5
                )
                self.assertFalse(decision.allowed)
                self.assertEqual(decision.reason, f"robots_unreachable:http_status:{status}")
                self.assertEqual(decision.source_digest, EMPTY_DIGEST)
                self.assertIsNone(decision.crawl_delay_seconds)

    def test_robots_parsing_limit_is_at_least_500_kib(self):
        body = b"# " + b"x" * 1022 + b"\n"
        body = body * 500 + b"User-agent: *\nDisallow: /\n"
        self.assertGreater(len(body), 500 * 1024)
        self.assertLessEqual(len(body), 512 * 1024)
        seen = []

        def transport(url, *, timeout_seconds, max_bytes):
            seen.append((url, max_bytes))
            return RawHttpResponse(url, 200, {"content-type": "text/plain"}, body)

        client = SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport)
        decision = client.fetch_robots("https://example.com/page", timeout_seconds=5)
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, "robots_disallow")
        self.assertEqual(seen[-1][0], "https://example.com/robots.txt")
        self.assertGreaterEqual(seen[-1][1], 500 * 1024)

    def test_oversized_error_body_keeps_the_status_semantics(self):
        for status, allowed, reason in (
            (403, True, "robots_allowed"),
            (503, False, "robots_unreachable:http_status:503"),
        ):
            with self.subTest(status=status):

                def transport(url, *, timeout_seconds, max_bytes, status=status):
                    return RawHttpResponse(url, status, {}, b"x" * (600 * 1024))

                client = SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport)
                decision = client.fetch_robots("https://example.com/page", timeout_seconds=5)
                self.assertEqual(decision.allowed, allowed)
                self.assertEqual(decision.reason, reason)
                self.assertEqual(decision.source_digest, EMPTY_DIGEST)

    def test_oversized_robots_file_still_fails_closed(self):
        body = b"x" * (512 * 1024 + 1)

        def transport(url, *, timeout_seconds, max_bytes):
            return RawHttpResponse(url, 200, {"content-type": "text/plain"}, body)

        client = SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport)
        with self.assertRaisesRegex(
            IngestionError, "robots_unavailable:response_exceeds_byte_budget"
        ):
            client.fetch_robots("https://example.com/page", timeout_seconds=5)

    def test_robots_unreachable_refuses_with_a_refusal_receipt(self):
        def transport(url, *, timeout_seconds, max_bytes):
            if url.endswith("/robots.txt"):
                return RawHttpResponse(url, 503, {"content-type": "text/plain"}, b"")
            return RawHttpResponse(url, 404, {}, b"")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "robots_unreachable:http_status:503"):
                self._controller(transport).ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
            staged = list((root / "staging").glob("*.json"))
        self.assertEqual(staged, [])
        self.assertEqual(len(refusals), 1)
        self.assertEqual(validate_named(refusals[0], "refusal-receipt"), [])
        self.assertEqual(refusals[0]["stage"], "robots")
        self.assertEqual(refusals[0]["reason"], "robots_unreachable:http_status:503")

    def test_4xx_robots_status_admits_the_page(self):
        def transport(url, *, timeout_seconds, max_bytes):
            if url.endswith("/robots.txt"):
                return RawHttpResponse(url, 403, {}, b"forbidden")
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            return RawHttpResponse(
                url,
                200,
                {"content-type": "text/html"},
                b"<html><body>Useful fixture body with sufficient quality.</body></html>",
            )

        with tempfile.TemporaryDirectory() as directory:
            outcome = self._controller(transport).ingest(
                self._request(), stage_root=Path(directory)
            )
            receipt = json.loads(outcome.stage_receipt.read_text(encoding="utf-8"))
        self.assertEqual(receipt["robots_decision"], "allowed")
        self.assertEqual(receipt["robots_reason"], "robots_allowed")
        self.assertEqual(receipt["robots_sha256"], EMPTY_DIGEST)

    def test_page_robots_unreachable_refuses_the_crawl_page(self):
        from web_ingestion import ExtractedPage

        def transport(url, *, timeout_seconds, max_bytes):
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            if url.endswith("/robots.txt") and "other.example" in url:
                return RawHttpResponse(url, 503, {"content-type": "text/plain"}, b"")
            if url.endswith("/robots.txt"):
                return RawHttpResponse(
                    url, 200, {"content-type": "text/plain"}, b"User-agent: *\nDisallow:\n"
                )
            return RawHttpResponse(
                url, 200, {"content-type": "text/html"}, b"<html><body>page</body></html>"
            )

        workloads = {
            "fixture-workload": {
                "id": "fixture-workload",
                "url": "https://example.com/",
                "purpose": "validate the controlled crawl route",
                "mode": "crawl",
                "max_pages": 1,
                "timeout_seconds": 30,
            }
        }
        request = IngestionRequest(
            url="https://example.com/",
            purpose="validate the controlled crawl route",
            mode="crawl",
            max_pages=1,
            timeout_seconds=30,
        )
        controller = IngestionController(
            http_client=SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport),
            static_extractor=lambda _: "unused",
            browser_handler=lambda _: [
                ExtractedPage("page text", "Page", "https://other.example/page")
            ],
            workloads=workloads,
            resolver=PUBLIC_RESOLVER,
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "no_page_admitted"):
                controller.ingest(request, stage_root=root)
            refusals = self._refusals(root)
            staged = list((root / "staging").glob("*.json")) if (root / "staging").exists() else []
        self.assertEqual(staged, [])
        page_refusal = next(entry for entry in refusals if entry["stage"] == "page_robots")
        self.assertEqual(page_refusal["reason"], "robots_unreachable:http_status:503")
        self.assertEqual(page_refusal["page_url"], "https://other.example/page")
