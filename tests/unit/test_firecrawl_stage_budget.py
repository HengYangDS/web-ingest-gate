import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from web_ingestion import IngestionError, IngestionRequest, runtime

REQUEST = IngestionRequest(
    url="https://example.com/",
    purpose="validate the controlled static route",
    mode="browser",
    max_pages=1,
    timeout_seconds=30,
)


def _admitted(remaining, workload_id="fixture-workload", robots=None):
    return (None, robots, None, workload_id, remaining)


class FirecrawlStageBudgetTests(unittest.TestCase):
    def test_adapter_call_receives_the_remaining_request_budget(self):
        seen = {}
        admitted = _admitted(12.5)

        class Client:
            def __init__(self, endpoint, *, timeout_seconds):
                seen["timeout"] = timeout_seconds

        class Controller:
            def __init__(self, **options):
                seen["handler"] = options["browser_handler"]

            def ingest(self, request, *, stage_root, admitted):
                seen["admitted"] = admitted
                return "outcome"

        with (
            patch.object(runtime, "firecrawl_runtime"),
            patch.object(runtime, "FirecrawlClient", Client),
            patch.object(runtime, "IngestionController", Controller),
        ):
            outcome = runtime.stage_with_firecrawl(
                REQUEST, Path("stage"), admitted=admitted, clock=lambda: 100.0
            )
        self.assertEqual(outcome, "outcome")
        self.assertEqual(seen["timeout"], 12.5)
        self.assertEqual(seen["admitted"], admitted)

    def test_crawl_mode_passes_the_admitted_crawl_delay_to_the_adapter(self):
        from web_ingestion.policy import RobotsDecision

        seen = {}
        request = IngestionRequest(
            url="https://example.com/",
            purpose="validate the controlled crawl route",
            mode="crawl",
            max_pages=2,
            timeout_seconds=30,
        )
        robots = RobotsDecision(allowed=True, reason="", crawl_delay_seconds=2.5)

        class Client:
            def __init__(self, endpoint, *, timeout_seconds):
                pass

            def crawl(self, url, *, max_pages, delay):
                seen["crawl"] = (url, max_pages, delay)
                return []

            def scrape(self, url):
                raise AssertionError("scrape called for crawl mode")

        class Controller:
            def __init__(self, **options):
                seen["handler"] = options["browser_handler"]

            def ingest(self, request, *, stage_root, admitted):
                return "outcome"

        with (
            patch.object(runtime, "firecrawl_runtime"),
            patch.object(runtime, "FirecrawlClient", Client),
            patch.object(runtime, "IngestionController", Controller),
        ):
            outcome = runtime.stage_with_firecrawl(
                request,
                Path("stage"),
                admitted=_admitted(12.5, robots=robots),
                clock=lambda: 100.0,
            )
            seen["handler"](request)
        self.assertEqual(outcome, "outcome")
        self.assertEqual(seen["crawl"], ("https://example.com/", 2, 2.5))

    def test_crawl_mode_omits_the_delay_when_the_declaration_does_not_respect_it(self):
        from web_ingestion import declarations
        from web_ingestion.policy import RobotsDecision

        seen = {}
        request = IngestionRequest(
            url="https://example.com/",
            purpose="validate the controlled crawl route",
            mode="crawl",
            max_pages=2,
            timeout_seconds=30,
        )
        robots = RobotsDecision(allowed=True, reason="", crawl_delay_seconds=2.5)

        class Client:
            def __init__(self, endpoint, *, timeout_seconds):
                pass

            def crawl(self, url, *, max_pages, delay):
                seen["delay"] = delay
                return []

        class Controller:
            def __init__(self, **options):
                seen["handler"] = options["browser_handler"]

            def ingest(self, request, *, stage_root, admitted):
                return "outcome"

        with (
            patch.object(runtime, "firecrawl_runtime"),
            patch.object(runtime, "FirecrawlClient", Client),
            patch.object(runtime, "IngestionController", Controller),
            patch.object(declarations, "respect_crawl_delay", return_value=False),
        ):
            runtime.stage_with_firecrawl(
                request,
                Path("stage"),
                admitted=_admitted(12.5, robots=robots),
                clock=lambda: 100.0,
            )
            seen["handler"](request)
        self.assertIsNone(seen["delay"])

    def test_topology_startup_time_is_deducted_from_the_adapter_budget(self):
        seen = {}
        admitted = _admitted(12.5)
        ticks = iter((100.0, 105.0))

        class Client:
            def __init__(self, endpoint, *, timeout_seconds):
                seen["timeout"] = timeout_seconds

        class Controller:
            def __init__(self, **options):
                pass

            def ingest(self, request, *, stage_root, admitted):
                return "outcome"

        with (
            patch.object(runtime, "firecrawl_runtime"),
            patch.object(runtime, "FirecrawlClient", Client),
            patch.object(runtime, "IngestionController", Controller),
        ):
            outcome = runtime.stage_with_firecrawl(
                REQUEST, Path("stage"), admitted=admitted, clock=lambda: next(ticks)
            )
        self.assertEqual(outcome, "outcome")
        self.assertEqual(seen["timeout"], 7.5)

    def test_topology_startup_that_exhausts_the_budget_refuses_after_teardown(self):
        events = []
        ticks = iter((100.0, 113.0))

        class Client:
            def __init__(self, *args, **kwargs):
                raise AssertionError("adapter constructed after budget exhausted")

        class Topology:
            def __enter__(self):
                events.append("start")
                return "http://127.0.0.1:13002"

            def __exit__(self, *args):
                events.append("teardown")
                return False

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with (
                patch.object(runtime, "firecrawl_runtime", return_value=Topology()),
                patch.object(runtime, "FirecrawlClient", Client),
                self.assertRaisesRegex(IngestionError, "request_timeout"),
            ):
                runtime.stage_with_firecrawl(
                    REQUEST,
                    root,
                    admitted=_admitted(12.5),
                    clock=lambda: next(ticks),
                )
            refusals = [
                json.loads(path.read_text(encoding="utf-8"))
                for path in sorted((root / "refusals").glob("*.json"))
            ]
        self.assertEqual(events, ["start", "teardown"])
        self.assertEqual(refusals[0]["stage"], "handler")
        self.assertEqual(refusals[0]["reason"], "request_timeout")
        self.assertEqual(refusals[0]["workload_id"], "fixture-workload")
        self.assertEqual(refusals[0]["requested_url"], "https://example.com/")

    def test_missing_admission_runs_preflight_before_the_topology_starts(self):
        events = []
        admitted = _admitted(9.0)

        class Controller:
            def __init__(self, **options):
                self.options = options

            def preflight(self, request, *, stage_root):
                events.append("preflight")
                return admitted

            def ingest(self, request, *, stage_root, admitted):
                events.append(("ingest", admitted))
                return "outcome"

        class Client:
            def __init__(self, endpoint, *, timeout_seconds):
                events.append(("client", timeout_seconds))

        class Topology:
            def __enter__(self):
                events.append("runtime")
                return "http://127.0.0.1:13002"

            def __exit__(self, *args):
                return False

        with (
            patch.object(runtime, "firecrawl_runtime", return_value=Topology()),
            patch.object(runtime, "FirecrawlClient", Client),
            patch.object(runtime, "IngestionController", Controller),
        ):
            outcome = runtime.stage_with_firecrawl(REQUEST, Path("stage"), clock=lambda: 100.0)
        self.assertEqual(outcome, "outcome")
        self.assertEqual(events, ["preflight", "runtime", ("client", 9.0), ("ingest", admitted)])

    def test_exhausted_budget_refuses_before_the_topology_starts(self):
        for remaining in (0.0, -1.0):
            with self.subTest(remaining=remaining), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with (
                    patch.object(
                        runtime, "firecrawl_runtime", side_effect=AssertionError("runtime started")
                    ),
                    self.assertRaisesRegex(IngestionError, "request_timeout"),
                ):
                    runtime.stage_with_firecrawl(REQUEST, root, admitted=_admitted(remaining))
                refusals = [
                    json.loads(path.read_text(encoding="utf-8"))
                    for path in sorted((root / "refusals").glob("*.json"))
                ]
            self.assertEqual(refusals[0]["stage"], "handler")
            self.assertEqual(refusals[0]["reason"], "request_timeout")
            self.assertEqual(refusals[0]["workload_id"], "fixture-workload")
            self.assertEqual(refusals[0]["requested_url"], "https://example.com/")


if __name__ == "__main__":
    unittest.main()
