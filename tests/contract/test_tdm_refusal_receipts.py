import json
import tempfile
import unittest
from pathlib import Path

from web_ingestion import HttpFetch, IngestionError, IngestionRequest
from web_ingestion.controller import IngestionController
from web_ingestion.policy import RobotsDecision, TdmSource
from web_ingestion.schema import validate_named


def PUBLIC_RESOLVER(_host):
    return ["93.184.216.34"]


class _FakeHttpClient:
    def __init__(self, *, tdm_text="[]"):
        self.calls = []
        self.tdm_text = tdm_text
        self.robots = RobotsDecision(True, "robots_allowed", None, "c" * 64)
        self.response = HttpFetch(
            requested_url="https://example.com/",
            final_url="https://example.com/final",
            status_code=200,
            headers={"Content-Type": "text/html"},
            body=b"<html><body>Useful fixture body with sufficient quality.</body></html>",
            redirect_chain=("https://example.com/", "https://example.com/final"),
        )

    def fetch_robots(self, url: str, *, timeout_seconds: float):
        self.calls.append(("robots", url))
        return self.robots

    def fetch_tdm(self, url: str, *, timeout_seconds: float):
        self.calls.append(("tdm", url))
        return TdmSource(self.tdm_text, "e" * 64)

    def fetch(self, url: str, *, timeout_seconds: float, max_bytes: int):
        self.calls.append(("fetch", url))
        return self.response


def _workloads(*, mode="static", purpose="validate the controlled static route"):
    return {
        "fixture-workload": {
            "id": "fixture-workload",
            "url": "https://example.com/",
            "purpose": purpose,
            "mode": mode,
            "max_pages": 1,
            "timeout_seconds": 30,
        }
    }


class TdmRefusalReceiptTests(unittest.TestCase):
    def _controller(self, http_client=None, **options):
        return IngestionController(
            http_client=http_client or _FakeHttpClient(),
            static_extractor=lambda _: "Useful fixture body with sufficient quality.",
            workloads=options.pop("workloads", _workloads()),
            resolver=PUBLIC_RESOLVER,
            **options,
        )

    def _request(self, **overrides):
        values = {
            "url": "https://example.com/",
            "purpose": "validate the controlled static route",
            "mode": "static",
            "max_pages": 1,
            "timeout_seconds": 30,
        }
        values.update(overrides)
        return IngestionRequest(**values)

    def _refusals(self, root: Path):
        directory = root / "refusals"
        if not directory.exists():
            return []
        return [
            json.loads(path.read_text(encoding="utf-8"))
            for path in sorted(directory.glob("*.json"))
        ]

    def test_tdm_file_reservation_is_decided_before_the_page_and_leaves_a_refusal(self):
        client = _FakeHttpClient(tdm_text=json.dumps([{"location": "/", "tdm-reservation": 1}]))
        controller = self._controller(http_client=client)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "tdm_reserved:file"):
                controller.ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(validate_named(refusals[0], "refusal-receipt"), [])
        self.assertEqual(
            client.calls, [("robots", "https://example.com/"), ("tdm", "https://example.com/")]
        )
        self.assertEqual(refusals[0]["stage"], "tdm")
        self.assertEqual(refusals[0]["reason"], "tdm_reserved:file")
        self.assertEqual(len(refusals[0]["signature"]), 128)

    def test_tdm_header_and_meta_reservations_refuse_after_the_page_fetch(self):
        for headers, body, source in (
            ({"Content-Type": "text/html", "TDM-Reservation": "1"}, b"<html></html>", "header"),
            (
                {"Content-Type": "text/html"},
                b'<html><head><meta name="tdm-reservation" content="1"></head></html>',
                "meta",
            ),
        ):
            client = _FakeHttpClient()
            client.response = HttpFetch(
                requested_url="https://example.com/",
                final_url="https://example.com/final",
                status_code=200,
                headers=headers,
                body=body,
                redirect_chain=("https://example.com/", "https://example.com/final"),
            )
            controller = self._controller(http_client=client)
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with self.assertRaisesRegex(IngestionError, f"tdm_reserved:{source}"):
                    controller.ingest(self._request(), stage_root=root)
                refusals = self._refusals(root)
                staging = root / "staging"
                staged = list(staging.glob("*.json")) if staging.exists() else []
            self.assertEqual(validate_named(refusals[0], "refusal-receipt"), [])
            self.assertEqual(refusals[0]["stage"], "tdm")
            self.assertEqual(refusals[0]["reason"], f"tdm_reserved:{source}")
            self.assertEqual(staged, [])
            self.assertIn(("fetch", "https://example.com/"), client.calls)

    def test_tdm_unavailable_file_refuses_under_tdm(self):
        class TdmUnavailable(_FakeHttpClient):
            def fetch_tdm(self, url: str, *, timeout_seconds: float):
                self.calls.append(("tdm", url))
                raise IngestionError("tdm_unavailable:http_status:500")

        client = TdmUnavailable()
        controller = self._controller(http_client=client)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "tdm_unavailable:http_status:500"):
                controller.ingest(self._request(), stage_root=root)
            refusals = self._refusals(root)
        self.assertEqual(refusals[0]["stage"], "tdm")
        self.assertNotIn(("fetch", "https://example.com/"), client.calls)

    def test_a_page_refused_by_tdm_reservation_leaves_a_page_refusal_receipt(self):
        from web_ingestion import ExtractedPage

        class PageTdmRefused(_FakeHttpClient):
            def fetch_tdm(self, url: str, *, timeout_seconds: float):
                self.calls.append(("tdm", url))
                if url.rstrip("/") == "https://example.com/blocked":
                    rules = json.dumps([{"location": "/blocked", "tdm-reservation": 1}])
                    return TdmSource(rules, "e" * 64)
                return TdmSource(self.tdm_text, "e" * 64)

        purpose = "validate page tdm refusal"
        controller = self._controller(
            http_client=PageTdmRefused(),
            workloads=_workloads(mode="browser", purpose=purpose),
            browser_handler=lambda _: [
                ExtractedPage("blocked body", "Blocked", "https://example.com/blocked")
            ],
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(IngestionError, "no_page_admitted"):
                controller.ingest(self._request(mode="browser", purpose=purpose), stage_root=root)
            refusals = self._refusals(root)
            staged = list((root / "staging").glob("*.json")) if (root / "staging").exists() else []
        self.assertEqual(staged, [])
        page_refusal = next(refusal for refusal in refusals if refusal["stage"] == "page_tdm")
        self.assertEqual(page_refusal["reason"], "tdm_reserved:file")
        self.assertEqual(page_refusal["page_url"], "https://example.com/blocked")


if __name__ == "__main__":
    unittest.main()
