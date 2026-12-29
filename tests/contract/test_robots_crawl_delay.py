import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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
            events.append(("fetch", url, round(timeout_seconds, 1)))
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
            clock=lambda: 0.0,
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
                ("fetch", "https://example.com/robots.txt", 15.0),
                ("fetch", "https://example.com/.well-known/tdmrep.json", 15.0),
                ("sleep", 3.0),
                ("fetch", "https://example.com/", 27.0),
            ],
        )

    def test_no_crawl_delay_does_not_wait(self):
        events = []
        with tempfile.TemporaryDirectory() as directory:
            self._controller(_transport(None, events), events).ingest(
                self._request(), stage_root=Path(directory)
            )
        self.assertNotIn("sleep", [event[0] for event in events])
        self.assertEqual(events[-1], ("fetch", "https://example.com/", 30.0))

    def test_false_declaration_skips_the_wait(self):
        from web_ingestion import declarations

        events = []
        with (
            mock.patch.object(declarations, "respect_crawl_delay", return_value=False),
            tempfile.TemporaryDirectory() as directory,
        ):
            self._controller(_transport(3, events), events).ingest(
                self._request(), stage_root=Path(directory)
            )
        self.assertNotIn("sleep", [event[0] for event in events])
        self.assertEqual(events[-1], ("fetch", "https://example.com/", 30.0))

    def test_crawl_delay_without_room_in_the_timeout_refuses_before_tdm(self):
        for delay in (30, 45):
            with self.subTest(delay=delay):
                events = []
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    with self.assertRaisesRegex(IngestionError, "crawl_delay_exceeds_timeout"):
                        self._controller(_transport(delay, events), events).ingest(
                            self._request(), stage_root=root
                        )
                    refusals = self._refusals(root)
                    staged = (
                        list((root / "staging").glob("*.json"))
                        if (root / "staging").exists()
                        else []
                    )
                self.assertEqual(staged, [])
                self.assertEqual(events, [("fetch", "https://example.com/robots.txt", 15.0)])
                self.assertEqual(len(refusals), 1)
                self.assertEqual(validate_named(refusals[0], "refusal-receipt"), [])
                self.assertEqual(refusals[0]["stage"], "robots")
                self.assertEqual(refusals[0]["reason"], "crawl_delay_exceeds_timeout")

    def test_policy_requires_respect_crawl_delay_declaration(self):
        from web_ingestion import declarations
        from web_ingestion.declarations import DeclarationError

        self.assertTrue(declarations.respect_crawl_delay())
        policy = json.loads(
            (ROOT / "system/policies/ingestion-policy.json").read_text(encoding="utf-8")
        )
        self.assertEqual(validate_named(policy, "ingestion-policy"), [])
        del policy["robots"]["respect_crawl_delay"]
        self.assertNotEqual(validate_named(policy, "ingestion-policy"), [])
        malformed = {"robots": {"respect_crawl_delay": "yes"}}
        with mock.patch.object(declarations, "ingestion_policy", return_value=malformed):
            with self.assertRaises(DeclarationError):
                declarations.respect_crawl_delay()
        with mock.patch.object(declarations, "ingestion_policy", return_value={}):
            with self.assertRaises(DeclarationError):
                declarations.respect_crawl_delay()

    def _redirect_transport(self, redirect_delay=None, events=None):
        def transport(url, *, timeout_seconds, max_bytes):
            if events is not None:
                events.append(("fetch", url, round(timeout_seconds, 1)))
            if url.endswith("/robots.txt"):
                body = b"User-agent: *\nDisallow:\n"
                if redirect_delay is not None and "other.example" in url:
                    body += f"Crawl-delay: {redirect_delay}\n".encode()
                return RawHttpResponse(url, 200, {"content-type": "text/plain"}, body)
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            if url == "https://example.com/":
                return RawHttpResponse(url, 302, {"Location": "https://other.example/page"}, b"")
            return RawHttpResponse(
                url,
                200,
                {"content-type": "text/html"},
                b"<html><body>Useful fixture body with sufficient quality.</body></html>",
            )

        return transport

    def test_destination_crawl_delay_waits_before_the_destination_request(self):
        events = []
        with tempfile.TemporaryDirectory() as directory:
            self._controller(self._redirect_transport(4, events), events).ingest(
                self._request(), stage_root=Path(directory)
            )
        names = [(event[0], event[1]) for event in events]
        self.assertIn(("sleep", 4.0), events)
        robots_index = names.index(("fetch", "https://other.example/robots.txt"))
        sleep_index = events.index(("sleep", 4.0))
        page_index = names.index(("fetch", "https://other.example/page"))
        self.assertLess(robots_index, sleep_index)
        self.assertLess(sleep_index, page_index)
        self.assertEqual(
            [event for event in events if event[1] == "https://other.example/page"],
            [("fetch", "https://other.example/page", 30.0)],
        )

    def test_destination_crawl_delay_without_room_refuses_before_the_request(self):
        events = []
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "crawl_delay_exceeds_timeout"):
                self._controller(self._redirect_transport(60, events), events).ingest(
                    self._request(), stage_root=root
                )
            refusals = self._refusals(root)
        self.assertNotIn("sleep", [event[0] for event in events])
        self.assertNotIn("https://other.example/page", [event[1] for event in events])
        self.assertEqual(refusals[0]["stage"], "hop_robots")
        self.assertEqual(refusals[0]["reason"], "crawl_delay_exceeds_timeout")
        self.assertEqual(refusals[0]["page_url"], "https://other.example/page")

    def test_false_declaration_skips_the_destination_wait(self):
        from web_ingestion import declarations

        events = []
        with (
            mock.patch.object(declarations, "respect_crawl_delay", return_value=False),
            tempfile.TemporaryDirectory() as directory,
        ):
            self._controller(self._redirect_transport(4, events), events).ingest(
                self._request(), stage_root=Path(directory)
            )
        self.assertNotIn("sleep", [event[0] for event in events])
        self.assertIn("https://other.example/page", [event[1] for event in events])

    def test_cached_destination_is_waited_on_every_request(self):
        events = []

        def transport(url, *, timeout_seconds, max_bytes):
            events.append(("fetch", url, round(timeout_seconds, 1)))
            if url.endswith("/robots.txt"):
                return RawHttpResponse(
                    url,
                    200,
                    {"content-type": "text/plain"},
                    b"User-agent: *\nDisallow:\nCrawl-delay: 2\n",
                )
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            if url == "https://example.com/":
                return RawHttpResponse(url, 302, {"Location": "https://example.com/loop"}, b"")
            return RawHttpResponse(url, 302, {"Location": "https://example.com/"}, b"")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "redirect_limit_exceeded"):
                self._controller(transport, events).ingest(self._request(), stage_root=root)
        sleeps = [event for event in events if event[0] == "sleep"]
        self.assertEqual(sleeps, [("sleep", 2.0)] * 6)

    def test_cached_destination_delay_without_room_refuses_before_the_request(self):
        from types import SimpleNamespace

        from web_ingestion import policy as policy_module
        from web_ingestion import transport as transport_module

        clock = SimpleNamespace(now=0.0)
        events = []

        def transport(url, *, timeout_seconds, max_bytes):
            events.append(("fetch", url, round(timeout_seconds, 1)))
            if url.endswith("/robots.txt"):
                return RawHttpResponse(
                    url,
                    200,
                    {"content-type": "text/plain"},
                    b"User-agent: *\nDisallow:\nCrawl-delay: 4\n",
                )
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            if url == "https://example.com/loop":
                clock.now += 20.0
                return RawHttpResponse(url, 302, {"Location": "https://example.com/"}, b"")
            return RawHttpResponse(url, 302, {"Location": "https://example.com/loop"}, b"")

        controller = self._clocked_controller(transport, clock, events)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with (
                mock.patch.object(transport_module, "time", self._fake_time(clock)),
                mock.patch.object(policy_module, "time", self._fake_time(clock)),
            ):
                with self.assertRaisesRegex(IngestionError, "crawl_delay_exceeds_timeout"):
                    controller.ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        sleeps = [event for event in events if event[0] == "sleep"]
        self.assertEqual(sleeps, [("sleep", 4.0), ("sleep", 4.0)])
        self.assertEqual(refusals[0]["stage"], "hop_robots")
        self.assertEqual(refusals[0]["reason"], "crawl_delay_exceeds_timeout")
        self.assertEqual(refusals[0]["page_url"], "https://example.com/")

    def test_fractional_crawl_delay_waits_before_the_page_request(self):
        from web_ingestion.policy import evaluate_robots

        decision = evaluate_robots("User-agent: *\nCrawl-delay: 0.5\n", "https://example.com/")
        self.assertEqual(decision.crawl_delay_seconds, 0.5)
        events = []
        with tempfile.TemporaryDirectory() as directory:
            self._controller(_transport(0.5, events), events).ingest(
                self._request(), stage_root=Path(directory)
            )
        self.assertIn(("sleep", 0.5), events)
        self.assertEqual(events[-1], ("fetch", "https://example.com/", 29.5))

    def test_parse_crawl_delay_accepts_whole_and_fractional_values(self):
        from web_ingestion.policy import parse_crawl_delay

        self.assertEqual(parse_crawl_delay("User-agent: *\nCrawl-delay: 0.5\n"), 0.5)
        self.assertEqual(parse_crawl_delay("User-agent: *\nCrawl-delay: 2\n"), 2.0)

    def test_parse_crawl_delay_ignores_invalid_values(self):
        from web_ingestion.policy import parse_crawl_delay

        for value in ("-1", "abc", "nan", "inf", "2.5.1", "", "1e3", "1_0", "+2", ".5", "5.", "-0"):
            with self.subTest(value=value):
                self.assertIsNone(parse_crawl_delay(f"User-agent: *\nCrawl-delay: {value}\n"))

    def test_parse_crawl_delay_uses_the_specific_group_before_wildcard(self):
        from web_ingestion.policy import parse_crawl_delay

        text = "User-agent: *\nCrawl-delay: 9\n\nUser-agent: web-ingest\nCrawl-delay: 0.5\n"
        self.assertEqual(parse_crawl_delay(text, user_agent="web-ingest"), 0.5)
        self.assertEqual(parse_crawl_delay(text, user_agent="other"), 9.0)

    def test_parse_crawl_delay_matches_the_agent_product_token_before_the_slash(self):
        from web_ingestion.policy import parse_crawl_delay

        text = "User-agent: *\nCrawl-delay: 1\n\nUser-agent: gate/1.0\nCrawl-delay: 5\n"
        self.assertEqual(parse_crawl_delay(text, user_agent="WebIngestGate/1.0"), 1.0)
        text = "User-agent: webingestgate\nCrawl-delay: 0.5\n"
        self.assertEqual(parse_crawl_delay(text, user_agent="WebIngestGate/1.0"), 0.5)

    def test_parse_crawl_delay_keeps_the_last_valid_value(self):
        from web_ingestion.policy import parse_crawl_delay

        text = "User-agent: *\nCrawl-delay: 3\nCrawl-delay: 0.25\nCrawl-delay: bad\n"
        self.assertEqual(parse_crawl_delay(text), 0.25)

    def test_preflight_fetches_share_one_request_timeout(self):
        from types import SimpleNamespace

        from web_ingestion import policy as policy_module
        from web_ingestion import transport as transport_module

        clock = SimpleNamespace(now=0.0)
        events = []

        def transport(url, *, timeout_seconds, max_bytes):
            events.append(("fetch", url, round(timeout_seconds, 1)))
            if url.endswith("/robots.txt"):
                clock.now += 10.0
                return RawHttpResponse(
                    url,
                    200,
                    {"content-type": "text/plain"},
                    b"User-agent: *\nDisallow:\nCrawl-delay: 3\n",
                )
            if url.endswith("/.well-known/tdmrep.json"):
                clock.now += 5.0
                return RawHttpResponse(url, 404, {}, b"")
            return RawHttpResponse(
                url,
                200,
                {"content-type": "text/html"},
                b"<html><body>Useful fixture body with sufficient quality.</body></html>",
            )

        controller = self._clocked_controller(transport, clock, events)
        with (
            mock.patch.object(transport_module, "time", self._fake_time(clock)),
            mock.patch.object(policy_module, "time", self._fake_time(clock)),
            tempfile.TemporaryDirectory() as directory,
        ):
            controller.ingest(self._request(), stage_root=Path(directory))
        self.assertEqual(
            events,
            [
                ("fetch", "https://example.com/robots.txt", 15.0),
                ("fetch", "https://example.com/.well-known/tdmrep.json", 15.0),
                ("sleep", 3.0),
                ("fetch", "https://example.com/", 12.0),
            ],
        )

    def test_slow_tdm_fetch_makes_the_crawl_delay_refuse_before_the_page(self):
        from types import SimpleNamespace

        from web_ingestion import policy as policy_module
        from web_ingestion import transport as transport_module

        clock = SimpleNamespace(now=0.0)
        events = []

        def transport(url, *, timeout_seconds, max_bytes):
            events.append(("fetch", url, round(timeout_seconds, 1)))
            if url.endswith("/robots.txt"):
                return RawHttpResponse(
                    url,
                    200,
                    {"content-type": "text/plain"},
                    b"User-agent: *\nDisallow:\nCrawl-delay: 10\n",
                )
            if url.endswith("/.well-known/tdmrep.json"):
                clock.now += 25.0
                return RawHttpResponse(url, 404, {}, b"")
            return RawHttpResponse(
                url,
                200,
                {"content-type": "text/html"},
                b"<html><body>Useful fixture body with sufficient quality.</body></html>",
            )

        controller = self._clocked_controller(transport, clock, events)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with (
                mock.patch.object(transport_module, "time", self._fake_time(clock)),
                mock.patch.object(policy_module, "time", self._fake_time(clock)),
            ):
                with self.assertRaisesRegex(IngestionError, "crawl_delay_exceeds_timeout"):
                    controller.ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        self.assertNotIn("sleep", [event[0] for event in events])
        self.assertNotIn("https://example.com/", [event[1] for event in events])
        self.assertEqual(refusals[0]["stage"], "robots")
        self.assertEqual(refusals[0]["reason"], "crawl_delay_exceeds_timeout")

    def test_final_origin_tdm_fetch_uses_the_remaining_request_timeout(self):
        from types import SimpleNamespace

        from web_ingestion import policy as policy_module
        from web_ingestion import transport as transport_module

        clock = SimpleNamespace(now=0.0)
        events = []

        def transport(url, *, timeout_seconds, max_bytes):
            events.append(("fetch", url, round(timeout_seconds, 1)))
            if url.endswith("/robots.txt"):
                return RawHttpResponse(
                    url, 200, {"content-type": "text/plain"}, b"User-agent: *\nDisallow:\n"
                )
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            if url == "https://example.com/":
                return RawHttpResponse(url, 302, {"Location": "https://other.example/page"}, b"")
            if url == "https://other.example/page":
                clock.now += 20.0
                return RawHttpResponse(
                    url,
                    200,
                    {"content-type": "text/html"},
                    b"<html><body>Useful fixture body with sufficient quality.</body></html>",
                )
            return RawHttpResponse(url, 404, {}, b"")

        controller = self._clocked_controller(transport, clock, events)
        with (
            mock.patch.object(transport_module, "time", self._fake_time(clock)),
            mock.patch.object(policy_module, "time", self._fake_time(clock)),
            tempfile.TemporaryDirectory() as directory,
        ):
            controller.ingest(self._request(), stage_root=Path(directory))
        self.assertIn(("fetch", "https://other.example/.well-known/tdmrep.json", 10.0), events)

    def _clocked_controller(self, transport, clock, events):
        def sleep(seconds):
            events.append(("sleep", seconds))
            clock.now += seconds

        return IngestionController(
            http_client=SafeHttpClient(resolver=PUBLIC_RESOLVER, transport=transport),
            static_extractor=lambda _: "Useful fixture body with sufficient quality.",
            workloads=_workloads(),
            resolver=PUBLIC_RESOLVER,
            sleep=sleep,
            clock=lambda: clock.now,
        )

    def _fake_time(self, clock):
        class FakeTime:
            def monotonic(self):
                return clock.now

        return FakeTime()

    def test_destination_budget_is_measured_after_its_robots_fetch(self):
        from types import SimpleNamespace

        from web_ingestion import policy as policy_module
        from web_ingestion import transport as transport_module

        clock = SimpleNamespace(now=0.0)
        events = []

        def transport(url, *, timeout_seconds, max_bytes):
            events.append(("fetch", url, round(timeout_seconds, 1)))
            if url.endswith("/robots.txt"):
                body = b"User-agent: *\nDisallow:\n"
                if "other.example" in url:
                    clock.now += 10.0
                    body += b"Crawl-delay: 4\n"
                return RawHttpResponse(url, 200, {"content-type": "text/plain"}, body)
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            if url == "https://example.com/":
                return RawHttpResponse(url, 302, {"Location": "https://other.example/page"}, b"")
            return RawHttpResponse(
                url,
                200,
                {"content-type": "text/html"},
                b"<html><body>Useful fixture body with sufficient quality.</body></html>",
            )

        controller = self._clocked_controller(transport, clock, events)
        with (
            mock.patch.object(transport_module, "time", self._fake_time(clock)),
            mock.patch.object(policy_module, "time", self._fake_time(clock)),
            tempfile.TemporaryDirectory() as directory,
        ):
            controller.ingest(self._request(), stage_root=Path(directory))
        page = [event for event in events if event[1] == "https://other.example/page"]
        self.assertEqual(page, [("fetch", "https://other.example/page", 16.0)])
        self.assertIn(("sleep", 4.0), events)

    def test_destination_delay_against_post_robots_budget_refuses_without_sleep(self):
        from types import SimpleNamespace

        from web_ingestion import policy as policy_module
        from web_ingestion import transport as transport_module

        clock = SimpleNamespace(now=0.0)
        events = []

        def transport(url, *, timeout_seconds, max_bytes):
            events.append(("fetch", url, round(timeout_seconds, 1)))
            if url.endswith("/robots.txt"):
                body = b"User-agent: *\nDisallow:\n"
                if "other.example" in url:
                    clock.now += 26.0
                    body += b"Crawl-delay: 4\n"
                return RawHttpResponse(url, 200, {"content-type": "text/plain"}, body)
            if url.endswith("/.well-known/tdmrep.json"):
                return RawHttpResponse(url, 404, {}, b"")
            if url == "https://example.com/":
                return RawHttpResponse(url, 302, {"Location": "https://other.example/page"}, b"")
            return RawHttpResponse(
                url,
                200,
                {"content-type": "text/html"},
                b"<html><body>Useful fixture body with sufficient quality.</body></html>",
            )

        controller = self._clocked_controller(transport, clock, events)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with (
                mock.patch.object(transport_module, "time", self._fake_time(clock)),
                mock.patch.object(policy_module, "time", self._fake_time(clock)),
            ):
                with self.assertRaisesRegex(IngestionError, "crawl_delay_exceeds_timeout"):
                    controller.ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        self.assertNotIn("sleep", [event[0] for event in events])
        self.assertNotIn("https://other.example/page", [event[1] for event in events])
        self.assertEqual(refusals[0]["stage"], "hop_robots")
        self.assertEqual(refusals[0]["reason"], "crawl_delay_exceeds_timeout")
        self.assertEqual(refusals[0]["page_url"], "https://other.example/page")
