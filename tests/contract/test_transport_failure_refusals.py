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


class TransportFailureRefusalTests(unittest.TestCase):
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

    def _refusals(self, root: Path):
        directory = root / "refusals"
        if not directory.exists():
            return []
        return [
            json.loads(path.read_text(encoding="utf-8"))
            for path in sorted(directory.glob("*.json"))
        ]

    def test_fetch_wraps_transport_oserrors_and_http_exceptions(self):
        import http.client
        import urllib.error

        for error, name in (
            (urllib.error.URLError("connection refused to 10.0.0.7"), "URLError"),
            (TimeoutError("timed out"), "TimeoutError"),
            (http.client.IncompleteRead(b""), "IncompleteRead"),
        ):

            def transport(url, *, timeout_seconds, max_bytes, error=error):
                raise error

            client = SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport)
            with self.assertRaises(IngestionError) as caught:
                client.fetch("https://example.com/", timeout_seconds=5, max_bytes=1024)
            self.assertEqual(str(caught.exception), f"network_error:{name}")
            self.assertNotIn("10.0.0.7", str(caught.exception))

    def test_fetch_robots_and_tdm_wrap_the_network_error(self):
        import urllib.error

        def transport(url, *, timeout_seconds, max_bytes):
            raise urllib.error.URLError("connection refused")

        client = SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport)
        with self.assertRaisesRegex(IngestionError, "robots_unavailable:network_error:URLError"):
            client.fetch_robots("https://example.com/", timeout_seconds=5)
        with self.assertRaisesRegex(IngestionError, "tdm_unavailable:network_error:URLError"):
            client.fetch_tdm("https://example.com/", timeout_seconds=5)

    def test_network_failure_at_robots_leaves_a_refusal_receipt(self):
        import urllib.error

        def transport(url, *, timeout_seconds, max_bytes):
            raise urllib.error.URLError("connection refused to 10.0.0.7")

        controller = self._controller(transport)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(
                IngestionError, r"robots_unavailable:network_error:URLError"
            ):
                controller.ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(len(refusals), 1)
        self.assertEqual(validate_named(refusals[0], "refusal-receipt"), [])
        self.assertEqual(refusals[0]["stage"], "robots")
        self.assertEqual(refusals[0]["reason"], "robots_unavailable:network_error:URLError")
        self.assertNotIn("10.0.0.7", json.dumps(refusals))

    def test_network_failure_at_tdm_and_page_leaves_refusal_receipts(self):
        import urllib.error

        def robots_ok_transport(tdm_status):
            def transport(url, *, timeout_seconds, max_bytes):
                if url.endswith("/robots.txt"):
                    return RawHttpResponse(
                        url, 200, {"Content-Type": "text/plain"}, b"User-agent: *\nDisallow:\n"
                    )
                if url.endswith("/.well-known/tdmrep.json"):
                    if tdm_status == "network":
                        raise urllib.error.URLError("connection refused")
                    return RawHttpResponse(url, tdm_status, {}, b"")
                raise urllib.error.URLError("connection refused")

            return transport

        for tdm_status, stage, reason in (
            ("network", "tdm", "tdm_unavailable:network_error:URLError"),
            (404, "transport", "network_error:URLError"),
        ):
            controller = self._controller(robots_ok_transport(tdm_status))
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with self.assertRaisesRegex(IngestionError, reason.split(":")[0]):
                    controller.ingest(self._request(), stage_root=root)
                refusals = self._refusals(root)
            self.assertEqual(len(refusals), 1)
            self.assertEqual(validate_named(refusals[0], "refusal-receipt"), [])
            self.assertEqual(refusals[0]["stage"], stage)
            self.assertEqual(refusals[0]["reason"], reason)
            self.assertEqual(refusals[0]["requested_url"], "https://example.com/")


if __name__ == "__main__":
    unittest.main()
