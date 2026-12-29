import json
import tempfile
import unittest
from pathlib import Path

from web_ingestion import IngestionError, IngestionRequest, RawHttpResponse, SafeHttpClient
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


def _loop_transport(clock=None, calls=None):
    def transport(url, *, timeout_seconds, max_bytes):
        if calls is not None:
            calls.append(url)
        if url.endswith("/robots.txt"):
            return RawHttpResponse(
                url,
                200,
                {"content-type": "text/plain"},
                b"User-agent: *\nDisallow:\nCrawl-delay: 4\n",
            )
        if url.endswith("/.well-known/tdmrep.json"):
            return RawHttpResponse(url, 404, {}, b"")
        if url == "https://example.com/":
            if clock is not None:
                clock.now += 10.0
            return RawHttpResponse(url, 302, {"Location": "https://example.com/loop"}, b"")
        if clock is not None:
            clock.now += 8.0
        return RawHttpResponse(url, 302, {"Location": "https://example.com/"}, b"")

    return transport


class CachedDestinationDelayTests(unittest.TestCase):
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

    def test_cached_destination_delay_equal_to_remaining_refuses(self):
        from types import SimpleNamespace
        from unittest import mock

        from web_ingestion import policy as policy_module
        from web_ingestion import transport as transport_module

        clock = SimpleNamespace(now=0.0)
        sleeps = []
        calls = []

        def sleep(seconds):
            sleeps.append(seconds)
            clock.now += seconds

        controller = IngestionController(
            http_client=SafeHttpClient(
                resolver=PUBLIC_RESOLVER, transport=_loop_transport(clock, calls)
            ),
            static_extractor=lambda _: "Useful fixture body with sufficient quality.",
            workloads=_workloads(),
            resolver=PUBLIC_RESOLVER,
            sleep=sleep,
            clock=lambda: clock.now,
        )
        fake_time = SimpleNamespace(monotonic=lambda: clock.now)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with (
                mock.patch.object(transport_module, "time", fake_time),
                mock.patch.object(policy_module, "time", fake_time),
                self.assertRaisesRegex(IngestionError, "crawl_delay_exceeds_timeout"),
            ):
                controller.ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(sleeps, [4.0, 4.0])
        self.assertEqual(calls.count("https://example.com/robots.txt"), 2)
        self.assertEqual(refusals[0]["stage"], "hop_robots")
        self.assertEqual(refusals[0]["reason"], "crawl_delay_exceeds_timeout")
        self.assertEqual(refusals[0]["page_url"], "https://example.com/")

    def test_cached_destination_skips_delay_when_declaration_is_false(self):
        from types import SimpleNamespace
        from unittest import mock

        from web_ingestion import declarations
        from web_ingestion import policy as policy_module
        from web_ingestion import transport as transport_module

        clock = SimpleNamespace(now=0.0)
        sleeps = []
        calls = []
        controller = IngestionController(
            http_client=SafeHttpClient(
                resolver=PUBLIC_RESOLVER, transport=_loop_transport(None, calls)
            ),
            static_extractor=lambda _: "Useful fixture body with sufficient quality.",
            workloads=_workloads(),
            resolver=PUBLIC_RESOLVER,
            sleep=sleeps.append,
            clock=lambda: clock.now,
        )
        fake_time = SimpleNamespace(monotonic=lambda: clock.now)
        with (
            mock.patch.object(declarations, "respect_crawl_delay", return_value=False),
            mock.patch.object(transport_module, "time", fake_time),
            mock.patch.object(policy_module, "time", fake_time),
            tempfile.TemporaryDirectory() as directory,
            self.assertRaisesRegex(IngestionError, "redirect_limit_exceeded"),
        ):
            controller.ingest(self._request(), stage_root=Path(directory))
        self.assertEqual(sleeps, [])
        self.assertEqual(calls.count("https://example.com/robots.txt"), 2)
        self.assertEqual(calls.count("https://example.com/"), 3)
        self.assertEqual(calls.count("https://example.com/loop"), 3)


if __name__ == "__main__":
    unittest.main()
