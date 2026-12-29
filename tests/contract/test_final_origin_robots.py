import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from web_ingestion import IngestionError, IngestionRequest, RawHttpResponse, SafeHttpClient
from web_ingestion.controller import IngestionController
from web_ingestion.schema import validate_named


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


def _transport(*, other_robots=b"User-agent: *\nDisallow: /\n", other_status=200, location=None):
    calls = []

    def transport(url, *, timeout_seconds, max_bytes):
        calls.append(url)
        if url.endswith("/robots.txt") and "other.example" in url:
            return RawHttpResponse(url, other_status, {"content-type": "text/plain"}, other_robots)
        if url.endswith("/robots.txt"):
            return RawHttpResponse(
                url, 200, {"content-type": "text/plain"}, b"User-agent: *\nDisallow:\n"
            )
        if url.endswith("/.well-known/tdmrep.json"):
            return RawHttpResponse(url, 404, {}, b"")
        if "other.example" in url:
            return RawHttpResponse(
                url, 200, {"content-type": "text/html"}, b"<html><body>other</body></html>"
            )
        if location == "https://example.com/final" and url == "https://example.com/final":
            return RawHttpResponse(
                url, 200, {"content-type": "text/html"}, b"<html><body>final</body></html>"
            )
        target = location or "https://other.example/page"
        return RawHttpResponse(url, 302, {"Location": target}, b"")

    return transport


class FinalOriginRobotsTests(unittest.TestCase):
    def _controller(self, transport):
        return IngestionController(
            http_client=SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport),
            static_extractor=lambda _: "Useful fixture body with sufficient quality.",
            workloads=_workloads(),
            resolver=PUBLIC_RESOLVER,
            sleep=lambda _: None,
        )

    def _request(self):
        return IngestionRequest(
            url="https://example.com/",
            purpose="validate the controlled static route",
            mode="static",
            max_pages=1,
            timeout_seconds=30,
        )

    def _refusals(self, root: Path):
        directory = root / "refusals"
        if not directory.exists():
            return []
        return [
            json.loads(path.read_text(encoding="utf-8"))
            for path in sorted(directory.glob("*.json"))
        ]

    def test_cross_origin_redirect_to_a_disallowing_origin_is_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "robots_disallow"):
                self._controller(_transport()).ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
            staged = list((root / "staging").glob("*.json"))
        self.assertEqual(staged, [])
        self.assertEqual(len(refusals), 1)
        self.assertEqual(validate_named(refusals[0], "refusal-receipt"), [])
        self.assertEqual(refusals[0]["stage"], "hop_robots")
        self.assertEqual(refusals[0]["reason"], "robots_disallow")

    def test_cross_origin_redirect_with_refused_content_signal_is_refused(self):
        body = b"User-agent: *\nDisallow:\nContent-Signal: ai-input=no\n"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "content_signal_disallow:ai-input"):
                self._controller(_transport(other_robots=body)).ingest(
                    self._request(), stage_root=root
                )
            refusals = self._refusals(root)
        self.assertEqual(validate_named(refusals[0], "refusal-receipt"), [])
        self.assertEqual(refusals[0]["stage"], "hop_content_signal")
        self.assertEqual(refusals[0]["reason"], "content_signal_disallow:ai-input")

    def test_cross_origin_redirect_with_unreachable_robots_is_refused_under_hop_robots(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "robots_unreachable:http_status:503"):
                self._controller(_transport(other_status=503)).ingest(
                    self._request(), stage_root=root
                )
            refusals = self._refusals(root)
        self.assertEqual(refusals[0]["stage"], "hop_robots")
        self.assertEqual(refusals[0]["reason"], "robots_unreachable:http_status:503")
        self.assertEqual(refusals[0]["page_url"], "https://other.example/page")

    def test_cross_origin_redirect_with_unavailable_robots_is_admitted(self):
        with tempfile.TemporaryDirectory() as directory:
            outcome = self._controller(_transport(other_status=403)).ingest(
                self._request(), stage_root=Path(directory)
            )
            receipt = json.loads(outcome.stage_receipt.read_text(encoding="utf-8"))
        self.assertEqual(receipt["robots_decision"], "allowed")
        self.assertEqual(receipt["robots_reason"], "robots_allowed")
        self.assertEqual(receipt["robots_sha256"], hashlib.sha256(b"").hexdigest())

    def test_admitted_cross_origin_page_records_the_final_origin_robots(self):
        body = b"User-agent: *\nDisallow:\nCrawl-delay: 2\n"
        with tempfile.TemporaryDirectory() as directory:
            outcome = self._controller(_transport(other_robots=body)).ingest(
                self._request(), stage_root=Path(directory)
            )
            receipt = json.loads(outcome.stage_receipt.read_text(encoding="utf-8"))
        self.assertEqual(receipt["final_url"], "https://other.example/page")
        self.assertEqual(receipt["robots_decision"], "allowed")
        self.assertEqual(receipt["robots_reason"], "robots_allowed")
        self.assertEqual(receipt["crawl_delay_seconds"], 2.0)
        self.assertEqual(
            receipt["robots_sha256"],
            __import__("hashlib").sha256(body).hexdigest(),
        )

    def test_hop_robots_refusal_carries_the_final_page_url(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "robots_disallow"):
                self._controller(_transport()).ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(refusals[0]["page_url"], "https://other.example/page")
        self.assertEqual(validate_named(refusals[0], "refusal-receipt"), [])

    def test_hop_robots_is_decided_before_the_content_type(self):
        def transport(url, *, timeout_seconds, max_bytes):
            if url.endswith("/robots.txt") and "other.example" in url:
                return RawHttpResponse(
                    url, 200, {"content-type": "text/plain"}, b"User-agent: *\nDisallow: /\n"
                )
            if url.endswith("/robots.txt"):
                return RawHttpResponse(
                    url, 200, {"content-type": "text/plain"}, b"User-agent: *\nDisallow:\n"
                )
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            if "other.example" in url:
                return RawHttpResponse(url, 200, {"content-type": "application/octet-stream"}, b"x")
            return RawHttpResponse(url, 302, {"Location": "https://other.example/page"}, b"")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "robots_disallow"):
                self._controller(transport).ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(refusals[0]["stage"], "hop_robots")

    def test_same_origin_redirect_to_a_disallowed_path_is_refused(self):
        def transport(url, *, timeout_seconds, max_bytes):
            if url.endswith("/robots.txt"):
                return RawHttpResponse(
                    url, 200, {"content-type": "text/plain"}, b"User-agent: *\nDisallow: /private\n"
                )
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            if url == "https://example.com/private/doc":
                return RawHttpResponse(
                    url, 200, {"content-type": "text/html"}, b"<html><body>private</body></html>"
                )
            return RawHttpResponse(url, 302, {"Location": "https://example.com/private/doc"}, b"")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "robots_disallow"):
                self._controller(transport).ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(refusals[0]["stage"], "hop_robots")
        self.assertEqual(refusals[0]["page_url"], "https://example.com/private/doc")

    def test_scheme_change_counts_as_a_changed_origin(self):
        def transport(url, *, timeout_seconds, max_bytes):
            if url == "https://example.com/robots.txt":
                return RawHttpResponse(
                    url, 200, {"content-type": "text/plain"}, b"User-agent: *\nDisallow: /\n"
                )
            if url.endswith("/robots.txt"):
                return RawHttpResponse(
                    url, 200, {"content-type": "text/plain"}, b"User-agent: *\nDisallow:\n"
                )
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            if url.startswith("https://example.com/"):
                return RawHttpResponse(
                    url, 200, {"content-type": "text/html"}, b"<html><body>tls</body></html>"
                )
            return RawHttpResponse(url, 302, {"Location": "https://example.com/page"}, b"")

        workload = _workloads()
        workload["fixture-workload"]["url"] = "http://example.com/"
        controller = IngestionController(
            http_client=SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport),
            static_extractor=lambda _: "Useful fixture body with sufficient quality.",
            workloads=workload,
            resolver=PUBLIC_RESOLVER,
        )
        request = IngestionRequest(
            url="http://example.com/",
            purpose="validate the controlled static route",
            mode="static",
            max_pages=1,
            timeout_seconds=30,
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "robots_disallow"):
                controller.ingest(request, stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(refusals[0]["stage"], "hop_robots")

    def test_admitted_page_content_signal_comes_from_the_final_origin(self):
        body = b"User-agent: *\nDisallow:\nContent-Signal: ai-input=yes\n"
        with tempfile.TemporaryDirectory() as directory:
            outcome = self._controller(_transport(other_robots=body)).ingest(
                self._request(), stage_root=Path(directory)
            )
            receipt = json.loads(outcome.stage_receipt.read_text(encoding="utf-8"))
        self.assertEqual(
            receipt["content_signal"],
            {"signal": "ai-input", "value": "yes", "decision": "allowed"},
        )

    def test_hop_robots_failure_does_not_leak_an_address(self):
        import urllib.error

        def transport(url, *, timeout_seconds, max_bytes):
            if url.endswith("/robots.txt") and "other.example" in url:
                raise urllib.error.URLError("connection refused to 10.0.0.7")
            if url.endswith("/robots.txt"):
                return RawHttpResponse(
                    url, 200, {"content-type": "text/plain"}, b"User-agent: *\nDisallow:\n"
                )
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            if "other.example" in url:
                return RawHttpResponse(url, 200, {"content-type": "text/html"}, b"<html></html>")
            return RawHttpResponse(url, 302, {"Location": "https://other.example/page"}, b"")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(
                IngestionError, "robots_unavailable:network_error:URLError"
            ):
                self._controller(transport).ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(refusals[0]["stage"], "hop_robots")
        self.assertNotIn("10.0.0.7", json.dumps(refusals))

    def test_same_origin_path_redirect_evaluates_the_final_path(self):
        calls = []

        def transport(url, *, timeout_seconds, max_bytes):
            calls.append(url)
            if url.endswith("/robots.txt"):
                return RawHttpResponse(
                    url, 200, {"content-type": "text/plain"}, b"User-agent: *\nDisallow:\n"
                )
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            if url == "https://example.com/final":
                return RawHttpResponse(
                    url, 200, {"content-type": "text/html"}, b"<html><body>final</body></html>"
                )
            return RawHttpResponse(url, 302, {"Location": "https://example.com/final"}, b"")

        with tempfile.TemporaryDirectory() as directory:
            outcome = self._controller(transport).ingest(
                self._request(), stage_root=Path(directory)
            )
        # The final path is evaluated against the same robots file for its own path.
        self.assertEqual(calls.count("https://example.com/robots.txt"), 2)
        self.assertIsNotNone(outcome.stage_receipt)

    def test_unchanged_canonical_final_url_does_not_fetch_robots_twice(self):
        calls = []

        def transport(url, *, timeout_seconds, max_bytes):
            calls.append(url)
            if url.endswith("/robots.txt"):
                return RawHttpResponse(
                    url, 200, {"content-type": "text/plain"}, b"User-agent: *\nDisallow:\n"
                )
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            return RawHttpResponse(
                url, 200, {"content-type": "text/html"}, b"<html><body>same</body></html>"
            )

        with tempfile.TemporaryDirectory() as directory:
            outcome = self._controller(transport).ingest(
                self._request(), stage_root=Path(directory)
            )
            staged = outcome.stage_receipt.exists()
        self.assertEqual(calls.count("https://example.com/robots.txt"), 1)
        self.assertTrue(staged)

    def test_intermediate_redirect_destination_is_checked_before_request(self):
        calls = []

        def transport(url, *, timeout_seconds, max_bytes):
            calls.append(url)
            if url == "https://example.com/robots.txt":
                return RawHttpResponse(
                    url, 200, {"content-type": "text/plain"}, b"User-agent: *\nDisallow:\n"
                )
            if url == "https://mid.example/robots.txt":
                return RawHttpResponse(
                    url, 200, {"content-type": "text/plain"}, b"User-agent: *\nDisallow: /\n"
                )
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            if url == "https://example.com/":
                return RawHttpResponse(url, 302, {"Location": "https://mid.example/page"}, b"")
            if url == "https://mid.example/page":
                return RawHttpResponse(url, 302, {"Location": "https://other.example/final"}, b"")
            return RawHttpResponse(
                url, 200, {"content-type": "text/html"}, b"<html><body>final</body></html>"
            )

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "robots_disallow"):
                self._controller(transport).ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        self.assertNotIn("https://mid.example/page", calls)
        self.assertNotIn("https://other.example/final", calls)
        self.assertEqual(refusals[0]["stage"], "hop_robots")
        self.assertEqual(refusals[0]["page_url"], "https://mid.example/page")

    def test_disallowed_destination_body_is_not_requested(self):
        calls = []

        def transport(url, *, timeout_seconds, max_bytes):
            calls.append(url)
            if url.endswith("/robots.txt") and "other.example" in url:
                return RawHttpResponse(
                    url, 200, {"content-type": "text/plain"}, b"User-agent: *\nDisallow: /\n"
                )
            if url.endswith("/robots.txt"):
                return RawHttpResponse(
                    url, 200, {"content-type": "text/plain"}, b"User-agent: *\nDisallow:\n"
                )
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            if url == "https://other.example/page":
                return RawHttpResponse(
                    url,
                    200,
                    {"content-type": "text/html"},
                    b"<html><body>other</body></html>",
                )
            return RawHttpResponse(url, 302, {"Location": "https://other.example/page"}, b"")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "robots_disallow"):
                self._controller(transport).ingest(self._request(), stage_root=root)
        self.assertIn("https://other.example/robots.txt", calls)
        self.assertNotIn("https://other.example/page", calls)

    def test_hop_robots_fetch_uses_the_remaining_request_budget(self):
        hop_timeouts = []

        def transport(url, *, timeout_seconds, max_bytes):
            if url.endswith("/robots.txt") and "other.example" in url:
                hop_timeouts.append(timeout_seconds)
                return RawHttpResponse(
                    url, 200, {"content-type": "text/plain"}, b"User-agent: *\nDisallow:\n"
                )
            if url.endswith("/robots.txt"):
                return RawHttpResponse(
                    url,
                    200,
                    {"content-type": "text/plain"},
                    b"User-agent: *\nDisallow:\nCrawl-delay: 25\n",
                )
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            if "other.example" in url:
                return RawHttpResponse(
                    url, 200, {"content-type": "text/html"}, b"<html><body>other</body></html>"
                )
            return RawHttpResponse(url, 302, {"Location": "https://other.example/page"}, b"")

        controller = IngestionController(
            http_client=SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport),
            static_extractor=lambda _: "Useful fixture body with sufficient quality.",
            workloads=_workloads(),
            resolver=PUBLIC_RESOLVER,
            sleep=lambda _: None,
        )
        with tempfile.TemporaryDirectory() as directory:
            controller.ingest(self._request(), stage_root=Path(directory))
        self.assertEqual(len(hop_timeouts), 1)
        self.assertGreater(hop_timeouts[0], 0.0)
        self.assertLessEqual(hop_timeouts[0], 5.0)

    def test_request_with_dot_segments_is_evaluated_by_its_canonical_path(self):
        def transport(url, *, timeout_seconds, max_bytes):
            if url.endswith("/robots.txt"):
                return RawHttpResponse(
                    url,
                    200,
                    {"content-type": "text/plain"},
                    b"User-agent: *\nDisallow: /private\n",
                )
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            return RawHttpResponse(
                url, 200, {"content-type": "text/html"}, b"<html><body>private</body></html>"
            )

        request = IngestionRequest(
            url="https://example.com/a/../private",
            purpose="validate the controlled static route",
            mode="static",
            max_pages=1,
            timeout_seconds=30,
        )
        workloads = _workloads()
        workloads["fixture-workload"]["url"] = "https://example.com/private"
        controller = IngestionController(
            http_client=SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport),
            static_extractor=lambda _: "Useful fixture body with sufficient quality.",
            workloads=workloads,
            resolver=PUBLIC_RESOLVER,
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "robots_disallow"):
                controller.ingest(request, stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(refusals[0]["stage"], "robots")

    def test_redirect_loop_reuses_cached_destination_robots_and_stops_at_the_hop_limit(self):
        calls = []

        def transport(url, *, timeout_seconds, max_bytes):
            calls.append(url)
            if url.endswith("/robots.txt"):
                return RawHttpResponse(
                    url, 200, {"content-type": "text/plain"}, b"User-agent: *\nDisallow:\n"
                )
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            if url == "https://example.com/":
                return RawHttpResponse(url, 302, {"Location": "https://example.com/a"}, b"")
            if url == "https://example.com/a":
                return RawHttpResponse(url, 302, {"Location": "https://example.com/b"}, b"")
            return RawHttpResponse(url, 302, {"Location": "https://example.com/a"}, b"")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "redirect_limit_exceeded"):
                self._controller(transport).ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(calls.count("https://example.com/robots.txt"), 3)
        self.assertEqual(refusals[0]["stage"], "transport")
        self.assertEqual(refusals[0]["reason"], "redirect_limit_exceeded")


if __name__ == "__main__":
    unittest.main()
