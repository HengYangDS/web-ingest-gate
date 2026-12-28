import json
import tempfile
import unittest
from pathlib import Path

from web_ingestion import IngestionError, IngestionRequest, RawHttpResponse, SafeHttpClient
from web_ingestion.controller import IngestionController
from web_ingestion.policy import TargetPolicy, validate_target
from web_ingestion.schema import validate_named


def PUBLIC_RESOLVER(_host):
    return ["93.184.216.34"]


def _workloads(url="https://example.com/"):
    return {
        "fixture-workload": {
            "id": "fixture-workload",
            "url": url,
            "purpose": "validate the controlled static route",
            "mode": "static",
            "max_pages": 1,
            "timeout_seconds": 30,
        }
    }


class InvalidUrlRefusalTests(unittest.TestCase):
    def test_validate_target_refuses_a_malformed_url(self):
        for url in ("https://example.com:99999/", "https://example.com:abc/", "https://[::1/"):
            decision = validate_target(url, policy=TargetPolicy(), resolver=PUBLIC_RESOLVER)
            self.assertFalse(decision.allowed)
            self.assertEqual(decision.canonical_url, "")
            self.assertEqual(decision.reason, "invalid_url")

    def test_controller_records_a_refusal_receipt_for_a_malformed_request_url(self):
        controller = IngestionController(workloads={}, resolver=PUBLIC_RESOLVER)
        request = IngestionRequest(
            url="https://example.com:99999/",
            purpose="malformed url",
            mode="static",
            max_pages=1,
            timeout_seconds=30,
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "invalid_url"):
                controller.ingest(request, stage_root=root)
            refusals = [
                json.loads(path.read_text(encoding="utf-8"))
                for path in sorted((root / "refusals").glob("*.json"))
            ]
        self.assertEqual(len(refusals), 1)
        self.assertEqual(validate_named(refusals[0], "refusal-receipt"), [])
        self.assertEqual(refusals[0]["stage"], "target")
        self.assertEqual(refusals[0]["reason"], "invalid_url")
        self.assertNotIn("requested_url", refusals[0])

    def test_malformed_redirect_location_is_an_ingestion_error(self):
        responses = [
            RawHttpResponse(
                url="https://example.com/start",
                status_code=302,
                headers={"Location": "https://example.com:99999/"},
                body=b"",
            )
        ]

        def transport(url, *, timeout_seconds, max_bytes):
            return responses.pop(0)

        client = SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport)
        with self.assertRaises(IngestionError) as caught:
            client.fetch("https://example.com/start", timeout_seconds=5, max_bytes=1024)
        self.assertEqual(str(caught.exception), "invalid_url")

    def test_malformed_bracketed_redirect_location_is_an_ingestion_error(self):
        responses = [
            RawHttpResponse(
                url="https://example.com/start",
                status_code=302,
                headers={"Location": "https://[::1/robots.txt"},
                body=b"",
            )
        ]

        def transport(url, *, timeout_seconds, max_bytes):
            return responses.pop(0)

        client = SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport)
        with self.assertRaises(IngestionError) as caught:
            client.fetch("https://example.com/start", timeout_seconds=5, max_bytes=1024)
        self.assertEqual(str(caught.exception), "invalid_url")

    def test_robots_and_tdm_fetch_wrap_a_malformed_url(self):
        client = SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=lambda *a, **k: None)
        with self.assertRaisesRegex(IngestionError, "robots_unavailable:invalid_url"):
            client.fetch_robots("https://[::1/", timeout_seconds=5)
        with self.assertRaisesRegex(IngestionError, "tdm_unavailable:invalid_url"):
            client.fetch_tdm("https://[::1/", timeout_seconds=5)

    def test_robots_fetch_with_a_malformed_redirect_leaves_a_refusal_receipt(self):
        def transport(url, *, timeout_seconds, max_bytes):
            if url.endswith("/robots.txt"):
                return RawHttpResponse(
                    url, 302, {"Location": "https://example.com:99999/robots.txt"}, b""
                )
            return RawHttpResponse(url, 200, {}, b"")

        controller = IngestionController(
            http_client=SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport),
            static_extractor=lambda _: "unused",
            workloads=_workloads(),
            resolver=PUBLIC_RESOLVER,
        )
        request = IngestionRequest(
            url="https://example.com/",
            purpose="validate the controlled static route",
            mode="static",
            max_pages=1,
            timeout_seconds=30,
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "robots_unavailable:invalid_url"):
                controller.ingest(request, stage_root=root)
            refusals = [
                json.loads(path.read_text(encoding="utf-8"))
                for path in sorted((root / "refusals").glob("*.json"))
            ]
        self.assertEqual(refusals[0]["stage"], "robots")
        self.assertEqual(refusals[0]["reason"], "robots_unavailable:invalid_url")


if __name__ == "__main__":
    unittest.main()
