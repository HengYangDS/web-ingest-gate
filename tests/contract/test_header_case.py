import tempfile
import unittest
from pathlib import Path

from web_ingestion import IngestionError, IngestionRequest, RawHttpResponse, SafeHttpClient
from web_ingestion.contracts import header_value
from web_ingestion.controller import IngestionController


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


class HeaderCaseTests(unittest.TestCase):
    def test_header_value_matches_names_without_regard_to_case(self):
        headers = {"content-type": "text/html", "X-Test": "1"}
        self.assertEqual(header_value(headers, "Content-Type"), "text/html")
        self.assertEqual(header_value(headers, "x-test"), "1")
        self.assertIsNone(header_value(headers, "Location"))

    def test_lowercase_location_header_is_followed(self):
        responses = [
            RawHttpResponse(
                url="https://example.com/start",
                status_code=302,
                headers={"location": "/final"},
                body=b"",
            ),
            RawHttpResponse(
                url="https://example.com/final",
                status_code=200,
                headers={"content-type": "text/html"},
                body=b"<html></html>",
            ),
        ]

        def transport(url, *, timeout_seconds, max_bytes):
            return responses.pop(0)

        fetch = SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport).fetch(
            "https://example.com/start", timeout_seconds=5, max_bytes=1024
        )

        self.assertEqual(fetch.final_url, "https://example.com/final")
        self.assertEqual(
            fetch.redirect_chain, ("https://example.com/start", "https://example.com/final")
        )

    def _controller(self, transport):
        return IngestionController(
            http_client=SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport),
            static_extractor=lambda _: "Useful fixture body with sufficient quality.",
            workloads=_workloads(),
        )

    def _request(self):
        return IngestionRequest(
            url="https://example.com/",
            purpose="validate the controlled static route",
            mode="static",
            max_pages=1,
            timeout_seconds=30,
        )

    def _static_transport(self, page_headers, page_body=b"<html><body>ok</body></html>"):
        def transport(url, *, timeout_seconds, max_bytes):
            if url.endswith("/robots.txt"):
                return RawHttpResponse(url, 200, {"content-type": "text/plain"}, b"User-agent: *\n")
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            return RawHttpResponse(url, 200, page_headers, page_body)

        return transport

    def test_lowercase_content_type_is_admitted_and_recorded(self):
        controller = self._controller(
            self._static_transport({"content-type": "text/html; charset=utf-8"})
        )
        with tempfile.TemporaryDirectory() as directory:
            outcome = controller.ingest(self._request(), stage_root=Path(directory))
            receipt = outcome.stage_receipt.read_text(encoding="utf-8")
        self.assertIn('"content_type": "text/html; charset=utf-8"', receipt)

    def test_lowercase_content_type_keeps_the_tdm_html_meta_check(self):
        controller = self._controller(
            self._static_transport(
                {"content-type": "text/html"},
                b'<html><head><meta name="tdm-reservation" content="1"></head></html>',
            )
        )
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(IngestionError, "tdm_reserved:meta"):
                controller.ingest(self._request(), stage_root=Path(directory))


if __name__ == "__main__":
    unittest.main()
