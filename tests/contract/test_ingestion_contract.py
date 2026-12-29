import hashlib
import http.server
import ipaddress
import json
import os
import ssl
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest import mock


class RequestContractTests(unittest.TestCase):
    def test_requires_purpose_mode_budget_and_timeout(self):
        from web_ingestion import IngestionError, IngestionRequest

        with self.assertRaisesRegex(IngestionError, "purpose"):
            IngestionRequest(
                url="https://example.com/",
                purpose=" ",
                mode="static",
                max_pages=1,
                timeout_seconds=30,
            )
        with self.assertRaisesRegex(IngestionError, "max_pages"):
            IngestionRequest(
                url="https://example.com/",
                purpose="fixture",
                mode="static",
                max_pages=11,
                timeout_seconds=30,
            )
        with self.assertRaisesRegex(IngestionError, "timeout"):
            IngestionRequest(
                url="https://example.com/",
                purpose="fixture",
                mode="static",
                max_pages=1,
                timeout_seconds=0,
            )

    def test_enforces_the_route_specific_page_budget(self):
        from web_ingestion import IngestionError, IngestionRequest

        for mode in ("static", "browser"):
            with (
                self.subTest(mode=mode),
                self.assertRaisesRegex(IngestionError, "max_pages_for_mode"),
            ):
                IngestionRequest(
                    url="https://example.com/",
                    purpose="fixture",
                    mode=mode,
                    max_pages=2,
                    timeout_seconds=30,
                )


class SafeTransportTests(unittest.TestCase):
    def test_rejects_a_redirect_before_following_it_into_private_space(self):
        from web_ingestion import IngestionError, RawHttpResponse, SafeHttpClient

        calls = []

        def resolver(host: str):
            return ["93.184.216.34"]

        def transport(url: str, *, timeout_seconds: float, max_bytes: int):
            calls.append(url)
            return RawHttpResponse(
                url=url,
                status_code=302,
                headers={"Location": "http://127.0.0.1:9999/private"},
                body=b"",
            )

        client = SafeHttpClient(resolver=resolver, transport=transport)
        with self.assertRaisesRegex(IngestionError, "blocked_ip:127.0.0.1"):
            client.fetch("https://example.com/start", timeout_seconds=5, max_bytes=1024)
        self.assertEqual(calls, ["https://example.com/start"])

    def test_fetch_tdm_reads_the_well_known_file_and_wraps_failures(self):
        import hashlib

        from web_ingestion import IngestionError, RawHttpResponse, SafeHttpClient
        from web_ingestion.tdm import TdmSource

        calls = []

        def resolver(host: str):
            return ["93.184.216.34"]

        def respond(status, body, headers=None):
            def transport(url: str, *, timeout_seconds: float, max_bytes: int):
                calls.append(url)
                return RawHttpResponse(
                    url=url, status_code=status, headers=headers or {}, body=body
                )

            return transport

        body = b'[{"location": "/", "tdm-reservation": 1}]'
        found = SafeHttpClient(resolver=resolver, transport=respond(200, body)).fetch_tdm(
            "https://example.com/page?x=1", timeout_seconds=5
        )
        missing = SafeHttpClient(resolver=resolver, transport=respond(404, b"")).fetch_tdm(
            "https://example.com/page", timeout_seconds=5
        )
        with self.assertRaisesRegex(IngestionError, "tdm_unavailable:http_status:503"):
            SafeHttpClient(resolver=resolver, transport=respond(503, b"")).fetch_tdm(
                "https://example.com/page", timeout_seconds=5
            )

        self.assertEqual(found, TdmSource(body.decode(), hashlib.sha256(body).hexdigest()))
        self.assertEqual(missing, TdmSource("", hashlib.sha256(b"").hexdigest()))
        self.assertEqual(calls, ["https://example.com/.well-known/tdmrep.json"] * 3)

    def test_fetch_keeps_every_hop_header_in_order(self):
        from web_ingestion import RawHttpResponse, SafeHttpClient

        def resolver(host: str):
            return ["93.184.216.34"]

        responses = [
            RawHttpResponse(
                url="https://example.com/start",
                status_code=302,
                headers={"Location": "/final", "tdm-reservation": "1"},
                body=b"",
            ),
            RawHttpResponse(
                url="https://example.com/final",
                status_code=200,
                headers={"Content-Type": "text/html"},
                body=b"<html></html>",
            ),
        ]

        def transport(url: str, *, timeout_seconds: float, max_bytes: int):
            return responses.pop(0)

        fetch = SafeHttpClient(resolver=resolver, transport=transport).fetch(
            "https://example.com/start", timeout_seconds=5, max_bytes=1024
        )

        self.assertEqual(fetch.headers, {"Content-Type": "text/html"})
        self.assertEqual(
            fetch.hop_headers,
            ({"Location": "/final", "tdm-reservation": "1"}, {"Content-Type": "text/html"}),
        )

    def test_refuses_a_certificate_the_host_trusts_outside_the_locked_roots(self):
        from web_ingestion.transport import default_transport

        with tempfile.TemporaryDirectory() as work:
            certificate, key = _self_signed_loopback_certificate(Path(work))
            tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            tls.load_cert_chain(certificate, key)
            server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _EmptyPageHandler)
            self.addCleanup(server.server_close)
            server.socket = tls.wrap_socket(server.socket, server_side=True)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.shutdown)
            url = f"https://127.0.0.1:{server.server_address[1]}/"
            host_trust = {"SSL_CERT_FILE": str(certificate), "no_proxy": "*"}
            with mock.patch.dict(os.environ, host_trust):
                # The host's own trust accepts this server, so only the transport's roots refuse it.
                with urllib.request.urlopen(
                    url, context=ssl.create_default_context(), timeout=5
                ) as response:
                    self.assertEqual(response.status, 200)
                with self.assertRaisesRegex(urllib.error.URLError, "CERTIFICATE_VERIFY_FAILED"):
                    default_transport(url, timeout_seconds=5, max_bytes=1024)


class _EmptyPageHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, format, *args):
        pass


def _self_signed_loopback_certificate(directory: Path) -> tuple[Path, Path]:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    key = ec.generate_private_key(ec.SECP256R1())
    public_key = key.public_key()
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "loopback test root")])
    now = datetime.now(UTC)
    usage = x509.KeyUsage(
        digital_signature=True,
        content_commitment=False,
        key_encipherment=False,
        data_encipherment=False,
        key_agreement=False,
        key_cert_sign=True,
        crl_sign=True,
        encipher_only=False,
        decipher_only=False,
    )
    loopback = x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address("127.0.0.1"))])
    signed = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(public_key)
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(minutes=30))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(usage, critical=True)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(public_key), critical=False)
        .add_extension(
            x509.AuthorityKeyIdentifier.from_issuer_public_key(public_key), critical=False
        )
        .add_extension(loopback, critical=False)
        .sign(key, hashes.SHA256())
    )
    certificate_path = directory / "certificate.pem"
    certificate_path.write_bytes(signed.public_bytes(serialization.Encoding.PEM))
    key_path = directory / "key.pem"
    key_path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    return certificate_path, key_path


class _FakeHttpClient:
    def __init__(self, *, robots_allowed=True, content_type="text/html"):
        from web_ingestion import HttpFetch
        from web_ingestion.policy import RobotsDecision

        self.calls = []
        self.robots = RobotsDecision(
            robots_allowed,
            "robots_allowed" if robots_allowed else "robots_disallow",
            None,
            "c" * 64,
        )
        self.tdm_text = "[]"
        self.response = HttpFetch(
            requested_url="https://example.com/",
            final_url="https://example.com/final",
            status_code=200,
            headers={"Content-Type": content_type},
            body=(
                b"<html><title>Fixture</title>"
                b"<body>Useful fixture body with sufficient quality.</body></html>"
            ),
            redirect_chain=("https://example.com/", "https://example.com/final"),
        )

    def fetch_robots(self, url: str, *, timeout_seconds: float):
        self.calls.append(("robots", url))
        return self.robots

    def fetch_tdm(self, url: str, *, timeout_seconds: float):
        from web_ingestion.tdm import TdmSource

        self.calls.append(("tdm", url))
        return TdmSource(self.tdm_text, "d" * 64)

    def fetch(self, url: str, *, timeout_seconds: float, max_bytes: int, robot_check=None):
        self.calls.append(("fetch", url))
        if robot_check is not None and self.response.final_url != url:
            robot_check(self.response.final_url, timeout_seconds)
        return self.response


def _workloads(
    *,
    url: str = "https://example.com/",
    purpose: str = "validate the controlled static route",
    mode: str = "static",
    max_pages: int = 1,
    timeout_seconds: int = 30,
):
    return {
        "fixture-workload": {
            "id": "fixture-workload",
            "url": url,
            "purpose": purpose,
            "mode": mode,
            "max_pages": max_pages,
            "timeout_seconds": timeout_seconds,
        }
    }


def PUBLIC_RESOLVER(host):
    return ["93.184.216.34"]


class ControllerReceiptTests(unittest.TestCase):
    # Shared helpers and receipt-shape tests; refusal receipts live in test_refusal_receipts.py.
    def _request(self, **overrides):
        from web_ingestion import IngestionRequest

        values = {
            "url": "https://example.com/",
            "purpose": "validate the controlled static route",
            "mode": "static",
            "max_pages": 1,
            "timeout_seconds": 30,
        }
        values.update(overrides)
        return IngestionRequest(**values)

    def _controller(self, http_client=None, **options):
        from web_ingestion import IngestionController

        return IngestionController(
            http_client=http_client or _FakeHttpClient(),
            static_extractor=lambda _: "Useful fixture body with sufficient quality.",
            workloads=options.pop("workloads", _workloads()),
            resolver=PUBLIC_RESOLVER,
            **options,
        )

    def _refusals(self, root: Path):
        directory = root / "refusals"
        if not directory.exists():
            return []
        return [
            json.loads(path.read_text(encoding="utf-8"))
            for path in sorted(directory.glob("*.json"))
        ]

    def test_stages_body_redacted_receipt_with_operational_fields(self):
        client = _FakeHttpClient()
        controller = self._controller(http_client=client)
        with tempfile.TemporaryDirectory() as directory:
            outcome = controller.ingest(self._request(), stage_root=Path(directory))
            persisted = json.loads(outcome.stage_receipt.read_text(encoding="utf-8"))

        self.assertEqual(outcome.route, "trafilatura")
        self.assertEqual(persisted["status"], "success")
        self.assertEqual(persisted["purpose"], "validate the controlled static route")
        self.assertEqual(persisted["workload_id"], "fixture-workload")
        self.assertEqual(persisted["policy_decision"], "admitted")
        self.assertEqual(persisted["policy_reason"], "authorized_workload:fixture-workload")
        self.assertEqual(persisted["robots_decision"], "allowed")
        self.assertEqual(persisted["robots_reason"], "robots_allowed")
        self.assertEqual(persisted["robots_sha256"], "c" * 64)
        self.assertEqual(
            persisted["content_signal"],
            {"signal": "ai-input", "value": "unspecified", "decision": "allowed"},
        )
        self.assertEqual(
            persisted["tdm_reservation"],
            {"value": "unspecified", "source": "none", "decision": "allowed"},
        )
        self.assertEqual(persisted["tdm_sha256"], "d" * 64)
        self.assertEqual(len(persisted["policy_version"]), 64)
        self.assertEqual(persisted["page_index"], 0)
        self.assertIn("issuer_key_id", persisted)
        self.assertIn("signature", persisted)
        self.assertEqual(
            persisted["raw_body_sha256"],
            hashlib.sha256(client.response.body).hexdigest(),
        )
        self.assertEqual(persisted["dedupe_decision"], "unique")
        self.assertEqual(
            persisted["redirect_chain"],
            ["https://example.com/", "https://example.com/final"],
        )
        self.assertNotIn("body", persisted)
        self.assertNotIn("content", persisted)
        self.assertNotIn("html", persisted)

    def test_duplicate_content_is_staged_but_cannot_be_promoted(self):
        from web_ingestion.policy import PromotionError
        from web_ingestion.staging import StageStore

        controller = self._controller()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = controller.ingest(self._request(), stage_root=root)
            duplicate = controller.ingest(self._request(), stage_root=root)
            persisted = json.loads(duplicate.stage_receipt.read_text(encoding="utf-8"))

            first_record = json.loads(first.stage_receipt.read_text(encoding="utf-8"))
            self.assertNotEqual(first_record["request_id"], persisted["request_id"])
            self.assertEqual(persisted["status"], "duplicate")
            self.assertEqual(persisted["dedupe_decision"], "duplicate")
            with self.assertRaises(PromotionError):
                StageStore(root).promote(duplicate.stage_receipt, explicit_confirmation=True)

    def test_browser_page_receipt_omits_the_raw_body_digest(self):
        from web_ingestion import ExtractedPage

        controller = self._controller(
            workloads=_workloads(mode="browser", purpose="validate browser receipt shape"),
            browser_handler=lambda _: [
                ExtractedPage("rendered body", "One", "https://example.com/one")
            ],
        )
        with tempfile.TemporaryDirectory() as directory:
            outcome = controller.ingest(
                self._request(mode="browser", purpose="validate browser receipt shape"),
                stage_root=Path(directory),
            )
            receipt = json.loads(outcome.stage_receipt.read_text(encoding="utf-8"))
        self.assertNotIn("raw_body_sha256", receipt)
        self.assertEqual(receipt["content_sha256"], hashlib.sha256(b"rendered body").hexdigest())

    def test_firecrawl_result_cannot_exceed_the_approved_page_budget(self):
        from web_ingestion import ExtractedPage, IngestionError

        controller = self._controller(
            workloads=_workloads(mode="browser", purpose="validate returned Firecrawl page budget"),
            browser_handler=lambda _: [
                ExtractedPage("first", "One", "https://example.com/one"),
                ExtractedPage("second", "Two", "https://example.com/two"),
            ],
        )
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(IngestionError, "discovered_count_exceeds_page_budget"):
                controller.ingest(
                    self._request(
                        mode="browser", purpose="validate returned Firecrawl page budget"
                    ),
                    stage_root=Path(directory),
                )


if __name__ == "__main__":
    unittest.main()


class RoutingManifestTests(unittest.TestCase):
    def test_routing_manifest_preserves_the_expected_disposable_boundary(self):
        root = Path(__file__).resolve().parents[2]
        routing = json.loads(
            (root / "system" / "projections" / "routing.json").read_text(encoding="utf-8")
        )

        self.assertEqual(routing["modes"]["static"]["route"], "trafilatura")
        self.assertEqual(routing["modes"]["browser"]["service"], "disposable_loopback_only")
        self.assertEqual(routing["modes"]["crawl"]["max_pages"], 10)
        self.assertIn("direct_rag_write", routing["excluded"])


class AuthorizedWorkloadTimingTests(unittest.TestCase):
    def test_ten_page_serial_firecrawl_workload_reserves_the_full_bounded_runtime(self):
        root = Path(__file__).resolve().parents[2]
        workloads = json.loads(
            (root / "system" / "policies" / "authorized-workloads.json").read_text(encoding="utf-8")
        )
        crawl = next(item for item in workloads["workloads"] if item["id"] == "crawl-quotes")

        self.assertEqual(crawl["mode"], "crawl")
        self.assertEqual(crawl["max_pages"], 10)
        self.assertEqual(crawl["timeout_seconds"], 120)
