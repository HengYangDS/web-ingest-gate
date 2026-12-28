import json
import tempfile
import unittest
from pathlib import Path

from web_ingestion import IngestionError, IngestionRequest, RawHttpResponse, SafeHttpClient
from web_ingestion.contracts import AdapterError
from web_ingestion.controller import IngestionController
from web_ingestion.schema import validate_named


def PUBLIC_RESOLVER(_host):
    return ["93.184.216.34"]


def _workloads(mode):
    return {
        "fixture-workload": {
            "id": "fixture-workload",
            "url": "https://example.com/",
            "purpose": "validate the controlled route",
            "mode": mode,
            "max_pages": 1,
            "timeout_seconds": 30,
        }
    }


def _transport(url, *, timeout_seconds, max_bytes):
    if url.endswith("/robots.txt"):
        return RawHttpResponse(url, 200, {"content-type": "text/plain"}, b"User-agent: *\n")
    if url.endswith("/.well-known/tdmrep.json"):
        return RawHttpResponse(url, 404, {}, b"")
    return RawHttpResponse(
        url, 200, {"content-type": "text/html"}, b"<html><body>fixture</body></html>"
    )


class HandlerFailureRefusalTests(unittest.TestCase):
    def _controller(self, mode, handler):
        return IngestionController(
            http_client=SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=_transport),
            browser_handler=handler,
            workloads=_workloads(mode),
            resolver=PUBLIC_RESOLVER,
        )

    def _request(self, mode):
        return IngestionRequest(
            url="https://example.com/",
            purpose="validate the controlled route",
            mode=mode,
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

    def test_browser_handler_adapter_error_leaves_a_handler_refusal_receipt(self):
        def handler(_request):
            raise AdapterError("firecrawl internal failure")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "handler_error:AdapterError"):
                self._controller("browser", handler).ingest(
                    self._request("browser"), stage_root=root
                )
            refusals = self._refusals(root)
            staged = list((root / "staging").glob("*.json")) if (root / "staging").exists() else []
        self.assertEqual(staged, [])
        self.assertEqual(len(refusals), 1)
        self.assertEqual(validate_named(refusals[0], "refusal-receipt"), [])
        self.assertEqual(refusals[0]["stage"], "handler")
        self.assertEqual(refusals[0]["reason"], "handler_error:AdapterError")
        self.assertEqual(refusals[0]["requested_url"], "https://example.com/")
        self.assertNotIn("firecrawl internal failure", json.dumps(refusals))

    def test_crawl_handler_oserror_leaves_a_handler_refusal_receipt_without_the_address(self):
        import urllib.error

        def handler(_request):
            raise urllib.error.URLError("connection refused to 10.0.0.7")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "handler_error:URLError"):
                self._controller("crawl", handler).ingest(self._request("crawl"), stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(len(refusals), 1)
        self.assertEqual(refusals[0]["stage"], "handler")
        self.assertEqual(refusals[0]["reason"], "handler_error:URLError")
        self.assertNotIn("10.0.0.7", json.dumps(refusals))

    def test_handler_payload_value_error_is_a_handler_refusal(self):
        def handler(_request):
            json.loads("not json")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "handler_error:JSONDecodeError"):
                self._controller("browser", handler).ingest(
                    self._request("browser"), stage_root=root
                )
            refusals = self._refusals(root)
        self.assertEqual(len(refusals), 1)
        self.assertEqual(refusals[0]["reason"], "handler_error:JSONDecodeError")

    def test_other_handler_exceptions_propagate_without_a_refusal_receipt(self):
        def unexpected(_request):
            raise RuntimeError("programming defect")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(RuntimeError, "programming defect"):
                self._controller("browser", unexpected).ingest(
                    self._request("browser"), stage_root=root
                )
            self.assertEqual(self._refusals(root), [])

        def refused(_request):
            raise IngestionError("static_extraction_empty")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "^static_extraction_empty$"):
                self._controller("browser", refused).ingest(
                    self._request("browser"), stage_root=root
                )
            self.assertEqual(self._refusals(root), [])


if __name__ == "__main__":
    unittest.main()
