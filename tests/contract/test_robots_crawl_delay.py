import json
import tempfile
import unittest
from pathlib import Path

from web_ingestion import IngestionError, IngestionRequest, RawHttpResponse, SafeHttpClient
from web_ingestion.controller import IngestionController
from web_ingestion.schema import validate_named

ROOT = Path(__file__).resolve().parents[2]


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


def _transport(crawl_delay=None, events=None):
    def transport(url, *, timeout_seconds, max_bytes):
        if events is not None:
            events.append(("fetch", url))
        if url.endswith("/robots.txt"):
            body = b"User-agent: *\nDisallow:\n"
            if crawl_delay is not None:
                body += f"Crawl-delay: {crawl_delay}\n".encode()
            return RawHttpResponse(url, 200, {"content-type": "text/plain"}, body)
        if url.endswith("/.well-known/tdmrep.json"):
            return RawHttpResponse(url, 404, {}, b"")
        return RawHttpResponse(
            url,
            200,
            {"content-type": "text/html"},
            b"<html><body>Useful fixture body with sufficient quality.</body></html>",
        )

    return transport


class RobotsCrawlDelayTests(unittest.TestCase):
    def _request(self):
        return IngestionRequest(
            url="https://example.com/",
            purpose="validate the controlled static route",
            mode="static",
            max_pages=1,
            timeout_seconds=30,
        )

    def _controller(self, transport, events):
        def sleep(seconds):
            events.append(("sleep", seconds))

        return IngestionController(
            http_client=SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport),
            static_extractor=lambda _: "Useful fixture body with sufficient quality.",
            workloads=_workloads(),
            resolver=PUBLIC_RESOLVER,
            sleep=sleep,
        )

    def _refusals(self, root: Path):
        directory = root / "refusals"
        if not directory.exists():
            return []
        return [
            json.loads(path.read_text(encoding="utf-8"))
            for path in sorted(directory.glob("*.json"))
        ]

    def test_crawl_delay_waits_before_the_page_request(self):
        events = []
        with tempfile.TemporaryDirectory() as directory:
            self._controller(_transport(3, events), events).ingest(
                self._request(), stage_root=Path(directory)
            )
        self.assertEqual(
            events,
            [
                ("fetch", "https://example.com/robots.txt"),
                ("fetch", "https://example.com/.well-known/tdmrep.json"),
                ("sleep", 3.0),
                ("fetch", "https://example.com/"),
            ],
        )

    def test_no_crawl_delay_does_not_wait(self):
        events = []
        with tempfile.TemporaryDirectory() as directory:
            self._controller(_transport(None, events), events).ingest(
                self._request(), stage_root=Path(directory)
            )
        self.assertNotIn("sleep", [event[0] for event in events])

    def test_crawl_delay_longer_than_the_timeout_refuses_before_the_page(self):
        events = []
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "crawl_delay_exceeds_timeout"):
                self._controller(_transport(45, events), events).ingest(
                    self._request(), stage_root=root
                )
            refusals = self._refusals(root)
            staged = list((root / "staging").glob("*.json")) if (root / "staging").exists() else []
        self.assertEqual(staged, [])
        self.assertNotIn(("fetch", "https://example.com/"), events)
        self.assertNotIn("sleep", [event[0] for event in events])
        self.assertEqual(len(refusals), 1)
        self.assertEqual(validate_named(refusals[0], "refusal-receipt"), [])
        self.assertEqual(refusals[0]["stage"], "robots")
        self.assertEqual(refusals[0]["reason"], "crawl_delay_exceeds_timeout")

    def test_policy_requires_respect_crawl_delay_declaration(self):
        from web_ingestion import declarations

        self.assertTrue(declarations.respect_crawl_delay())
        policy = json.loads(
            (ROOT / "system/policies/ingestion-policy.json").read_text(encoding="utf-8")
        )
        self.assertEqual(validate_named(policy, "ingestion-policy"), [])
        del policy["robots"]["respect_crawl_delay"]
        self.assertNotEqual(validate_named(policy, "ingestion-policy"), [])
