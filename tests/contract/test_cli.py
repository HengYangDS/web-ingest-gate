import unittest


class CliContractTests(unittest.TestCase):
    def test_ingest_parser_requires_explicit_operational_arguments(self):
        from web_ingestion.cli import build_parser

        parser = build_parser()
        with self.assertRaises(SystemExit):
            parser.parse_args(["ingest", "--url", "https://example.com/"])

        args = parser.parse_args(
            [
                "ingest",
                "--url",
                "https://example.com/",
                "--purpose",
                "fixture",
                "--mode",
                "static",
                "--max-pages",
                "1",
                "--timeout-seconds",
                "30",
                "--stage-root",
                "/tmp/stage",
            ]
        )
        self.assertEqual(args.mode, "static")
        self.assertEqual(args.max_pages, 1)

    def test_prepare_rag_requires_a_public_key(self):
        from web_ingestion.cli import build_parser

        parser = build_parser()
        with self.assertRaises(SystemExit):
            parser.parse_args(
                [
                    "prepare-rag",
                    "--bridge-root",
                    "/tmp/bridge",
                    "--receipt",
                    "/tmp/promoted.json",
                    "--confirm",
                ]
            )
        args = parser.parse_args(
            [
                "prepare-rag",
                "--bridge-root",
                "/tmp/bridge",
                "--receipt",
                "/tmp/promoted.json",
                "--public-key",
                "/tmp/ed25519.pub.pem",
                "--confirm",
            ]
        )
        self.assertEqual(str(args.public_key), "/tmp/ed25519.pub.pem")

    def test_validate_workloads_requires_an_explicit_evidence_path(self):
        from web_ingestion.cli import build_parser

        parser = build_parser()
        with self.assertRaises(SystemExit):
            parser.parse_args(["validate-workloads"])
        args = parser.parse_args(["validate-workloads", "--evidence", "/tmp/evidence.json"])
        self.assertEqual(str(args.evidence), "/tmp/evidence.json")


BROWSER_ARGS = [
    "ingest",
    "--url",
    "https://example.com/",
    "--purpose",
    "fixture",
    "--mode",
    "browser",
    "--max-pages",
    "1",
    "--timeout-seconds",
    "30",
    "--stage-root",
    "/tmp/stage",
]


class BrowserRouteTests(unittest.TestCase):
    def test_browser_request_is_staged_through_the_disposable_runtime(self):
        import io
        import json
        from contextlib import redirect_stdout
        from pathlib import Path
        from unittest.mock import patch

        from web_ingestion.cli import main
        from web_ingestion.contracts import IngestionOutcome

        outcome = IngestionOutcome("request", "firecrawl", (Path("/tmp/stage/staging/r.json"),), "")
        with (
            patch("web_ingestion.cli.IngestionController.preflight") as preflight,
            patch("web_ingestion.cli.stage_with_firecrawl", return_value=outcome) as runtime,
            redirect_stdout(io.StringIO()) as printed,
        ):
            self.assertEqual(main(BROWSER_ARGS), 0)

        preflight.assert_called_once()
        request, stage_root = runtime.call_args.args
        self.assertEqual((request.mode, stage_root), ("browser", Path("/tmp/stage")))
        document = json.loads(printed.getvalue())
        self.assertEqual(list(document)[:2], ["schema_version", "ok"])
        self.assertEqual(document["route"], "firecrawl")
        self.assertIs(document["ok"], True)

    def test_browser_request_is_admitted_before_the_runtime_can_start(self):
        import io
        import json
        from contextlib import redirect_stdout
        from unittest.mock import patch

        from web_ingestion import IngestionError
        from web_ingestion.cli import main

        private = [*BROWSER_ARGS]
        private[2] = "http://127.0.0.1/"
        printed = io.StringIO()
        with (
            patch(
                "web_ingestion.cli.IngestionController.preflight",
                side_effect=IngestionError("blocked_ip:127.0.0.1"),
            ),
            patch("web_ingestion.cli.stage_with_firecrawl") as runtime,
            redirect_stdout(printed),
        ):
            self.assertEqual(main(private), 1)
        runtime.assert_not_called()
        document = json.loads(printed.getvalue())
        self.assertIs(document["ok"], False)
        self.assertIn("blocked_ip", document["problem"]["evidence"])

    def test_runtime_and_schema_failures_are_rendered_as_refusals(self):
        import io
        import json
        from contextlib import redirect_stdout
        from unittest.mock import patch

        from web_ingestion.cli import main
        from web_ingestion.runtime import RuntimeFailure
        from web_ingestion.schema import SchemaValidationError

        for error in (
            RuntimeFailure("docker_image_inspect_failed: daemon not running"),
            SchemaValidationError("promotion-receipt validation failed"),
            TimeoutError("timed out"),
        ):
            with self.subTest(error=type(error).__name__):
                printed = io.StringIO()
                with (
                    patch("web_ingestion.cli.validate_authorized_workloads", side_effect=error),
                    redirect_stdout(printed),
                ):
                    self.assertEqual(main(["validate-workloads", "--evidence", "/tmp/e.json"]), 1)
                document = json.loads(printed.getvalue())
                self.assertEqual(list(document), ["schema_version", "ok", "problem"])
                self.assertIn(str(error), document["problem"]["evidence"])

    def test_json_flag_writes_the_document_on_a_terminal(self):
        import io
        import json
        from contextlib import redirect_stdout
        from pathlib import Path
        from unittest.mock import patch

        from web_ingestion.cli import main

        class Terminal(io.StringIO):
            def isatty(self) -> bool:
                return True

        printed = Terminal()
        with (
            patch(
                "web_ingestion.cli.validate_authorized_workloads", return_value=Path("/tmp/e.json")
            ),
            redirect_stdout(printed),
        ):
            self.assertEqual(main(["validate-workloads", "--evidence", "/tmp/e.json", "--json"]), 0)
        self.assertEqual(
            json.loads(printed.getvalue()),
            {"schema_version": 1, "ok": True, "evidence": "/tmp/e.json"},
        )

    def test_frame_quotes_a_next_command_whose_path_holds_a_space(self):
        import io
        from contextlib import redirect_stdout
        from pathlib import Path
        from unittest.mock import patch

        from web_ingestion.cli import main
        from web_ingestion.contracts import IngestionOutcome

        class Terminal(io.StringIO):
            def isatty(self) -> bool:
                return True

        outcome = IngestionOutcome("request", "static", (Path("/tmp/my stage/staging/r.json"),), "")
        printed = Terminal()
        with (
            patch("web_ingestion.cli.IngestionController") as controller,
            patch.dict("os.environ", {"COLUMNS": "200"}),
            redirect_stdout(printed),
        ):
            controller.return_value.ingest.return_value = outcome
            self.assertEqual(main([*STATIC_ARGS, "--stage-root", "/tmp/my stage"]), 0)
        self.assertIn(
            "next           web-ingest promote --stage-root '/tmp/my stage' "
            "--receipt '/tmp/my stage/staging/r.json' --confirm",
            printed.getvalue(),
        )

    def test_an_invalid_url_port_is_rendered_as_a_refusal(self):
        import io
        import json
        from contextlib import redirect_stdout
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from web_ingestion.cli import main

        with TemporaryDirectory() as directory:
            args = [*STATIC_ARGS, "--stage-root", directory]
            args[2] = "https://example.com:abc/"
            printed = io.StringIO()
            with redirect_stdout(printed):
                self.assertEqual(main(args), 1)
            refusals = list((Path(directory) / "refusals").glob("*.json"))
        document = json.loads(printed.getvalue())
        self.assertEqual(list(document), ["schema_version", "ok", "problem"])
        self.assertIn("invalid_url", document["problem"]["evidence"])
        self.assertEqual(len(refusals), 1)

    def test_a_malformed_firecrawl_payload_is_rendered_as_a_refusal(self):
        import io
        import json
        from contextlib import redirect_stdout
        from unittest.mock import patch

        from web_ingestion.cli import main

        error = json.JSONDecodeError("Expecting value", "<payload>", 0)
        printed = io.StringIO()
        with (
            patch("web_ingestion.cli.IngestionController.preflight"),
            patch("web_ingestion.cli.stage_with_firecrawl", side_effect=error),
            redirect_stdout(printed),
        ):
            self.assertEqual(main(BROWSER_ARGS), 1)
        document = json.loads(printed.getvalue())
        self.assertEqual(list(document), ["schema_version", "ok", "problem"])
        self.assertIn("Expecting value", document["problem"]["evidence"])

    def test_a_runtime_command_timeout_is_rendered_as_a_refusal(self):
        import io
        import json
        import subprocess
        from contextlib import redirect_stdout
        from unittest.mock import patch

        from web_ingestion.cli import REFUSAL_IMPACT, main

        error = subprocess.TimeoutExpired(["docker", "compose", "up"], 240)
        printed = io.StringIO()
        with (
            patch("web_ingestion.cli.IngestionController.preflight"),
            patch("web_ingestion.cli.stage_with_firecrawl", side_effect=error),
            redirect_stdout(printed),
        ):
            self.assertEqual(main(BROWSER_ARGS), 1)
        document = json.loads(printed.getvalue())
        self.assertEqual(list(document), ["schema_version", "ok", "problem"])
        self.assertIn("timed out", document["problem"]["evidence"])
        self.assertEqual(document["problem"]["impact"], REFUSAL_IMPACT["ingest"])


STATIC_ARGS = [
    "ingest",
    "--url",
    "https://example.com/",
    "--purpose",
    "fixture",
    "--mode",
    "static",
    "--max-pages",
    "1",
    "--timeout-seconds",
    "30",
]


class VerifyReceiptTests(unittest.TestCase):
    def _record(self):
        import hashlib

        from web_ingestion import declarations

        return {
            "candidate": "trafilatura",
            "request_id": "a" * 24,
            "workload_id": "static-example-domain",
            "purpose": "verify a signed receipt offline",
            "route": "trafilatura",
            "requested_url": "https://example.com/",
            "final_url": "https://example.com/",
            "source_url": "https://example.com/",
            "content_sha256": hashlib.sha256(b"fixture").hexdigest(),
            "status": "success",
            "content_type": "text/html",
            "fetched_at": "2026-07-14T00:00:00+00:00",
            "parser_version": "trafilatura@fixture",
            "robots_decision": "allowed",
            "robots_reason": "robots_allowed",
            "robots_sha256": "b" * 64,
            "crawl_delay_seconds": 0.0,
            "content_signal": {"signal": "ai-input", "value": "unspecified", "decision": "allowed"},
            "tdm_reservation": {"value": "unspecified", "source": "none", "decision": "allowed"},
            "tdm_sha256": hashlib.sha256(b"").hexdigest(),
            "policy_decision": "admitted",
            "policy_reason": "authorized_workload:static-example-domain",
            "policy_version": declarations.policy_version(),
            "redirect_chain": ["https://example.com/"],
            "dedupe_decision": "unique",
            "budget": {"max_pages": 1, "timeout_seconds": 30},
            "page_index": 0,
            "pages_discovered": 1,
            "quality": {"characters": 7, "title_present": False, "discovered_count": 1},
        }

    def test_a_signed_receipt_verifies_and_a_tampered_one_is_refused(self):
        import io
        import json
        from contextlib import redirect_stdout
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from web_ingestion.cli import main
        from web_ingestion.staging import StageStore

        with TemporaryDirectory() as directory:
            root = Path(directory)
            staged = StageStore(root).stage(self._record())
            public_key = root / "issuer" / "ed25519.pub.pem"
            printed = io.StringIO()
            with redirect_stdout(printed):
                code = main(
                    [
                        "verify-receipt",
                        "--receipt",
                        str(staged),
                        "--public-key",
                        str(public_key),
                        "--json",
                    ]
                )
            self.assertEqual(code, 0)
            document = json.loads(printed.getvalue())
            self.assertIs(document["ok"], True)
            self.assertEqual(document["verified"], "true")
            self.assertEqual(document["receipt_kind"], "staged")
            self.assertNotIn("promotion_state", document)

            tampered = json.loads(staged.read_text(encoding="utf-8"))
            tampered["final_url"] = "https://example.com/elsewhere"
            tampered_path = root / "tampered.json"
            tampered_path.write_text(json.dumps(tampered), encoding="utf-8")
            printed = io.StringIO()
            with redirect_stdout(printed):
                code = main(
                    [
                        "verify-receipt",
                        "--receipt",
                        str(tampered_path),
                        "--public-key",
                        str(public_key),
                        "--json",
                    ]
                )
            self.assertEqual(code, 1)
            document = json.loads(printed.getvalue())
            self.assertIs(document["ok"], False)
            self.assertIn("signature_invalid", document["problem"]["evidence"])

    def test_verify_receipt_reports_each_kind_and_refuses_a_non_receipt(self):
        import hashlib
        import io
        import json
        from contextlib import redirect_stdout
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from web_ingestion.cli import main
        from web_ingestion.integrity import load_issuer, sign_record
        from web_ingestion.staging import StageStore

        def verify(path, key):
            printed = io.StringIO()
            arguments = ["verify-receipt", "--receipt", str(path), "--public-key", str(key)]
            with redirect_stdout(printed):
                code = main([*arguments, "--json"])
            return code, json.loads(printed.getvalue())

        with TemporaryDirectory() as directory:
            root = Path(directory)
            store = StageStore(root)
            staged = store.stage(self._record())
            promoted = store.promote(staged, explicit_confirmation=True)
            refusal = store.record_refusal(
                stage="allowlist",
                reason="workload_not_authorized",
                requested_url_sha256=hashlib.sha256(b"https://example.com/").hexdigest(),
                purpose="fixture",
                mode="static",
            )
            signed = sign_record({"note": "not a receipt"}, load_issuer(root / "issuer"))
            non_receipt = root / "non-receipt.json"
            non_receipt.write_text(json.dumps(signed), encoding="utf-8")
            key = root / "issuer" / "ed25519.pub.pem"
            for path, kind in ((staged, "staged"), (promoted, "promoted"), (refusal, "refusal")):
                code, document = verify(path, key)
                self.assertEqual((code, document["receipt_kind"]), (0, kind))
                self.assertNotIn("promotion_state", document)
            code, document = verify(non_receipt, key)
            self.assertEqual(code, 1)
            self.assertIn("receipt_kind_unknown", document["problem"]["evidence"])

    def test_a_receipt_signed_by_another_issuer_is_refused(self):
        import io
        import json
        from contextlib import redirect_stdout
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from web_ingestion.cli import main
        from web_ingestion.staging import StageStore

        with TemporaryDirectory() as directory:
            root = Path(directory)
            staged = StageStore(root).stage(self._record())
            other = StageStore(root / "other")
            other.stage(self._record())
            printed = io.StringIO()
            with redirect_stdout(printed):
                code = main(
                    [
                        "verify-receipt",
                        "--receipt",
                        str(staged),
                        "--public-key",
                        str(root / "other" / "issuer" / "ed25519.pub.pem"),
                        "--json",
                    ]
                )
            self.assertEqual(code, 1)
            document = json.loads(printed.getvalue())
            self.assertIn("issuer_key_mismatch", document["problem"]["evidence"])

    def test_attestation_round_trip_and_refusals(self):
        import io
        import json
        from contextlib import redirect_stdout
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from web_ingestion.cli import main
        from web_ingestion.staging import StageStore

        with TemporaryDirectory() as directory:
            root = Path(directory)
            staged = StageStore(root).stage(self._record())
            attestation = root / "attestation.dsse.json"
            printed = io.StringIO()
            with redirect_stdout(printed):
                code = main(
                    [
                        "attest-receipt",
                        "--stage-root",
                        str(root),
                        "--receipt",
                        str(staged),
                        "--out",
                        str(attestation),
                        "--json",
                    ]
                )
            self.assertEqual(code, 0)
            self.assertEqual(
                json.loads(printed.getvalue())["payload_type"], "application/vnd.in-toto+json"
            )

            public_key = root / "issuer" / "ed25519.pub.pem"
            printed = io.StringIO()
            with redirect_stdout(printed):
                code = main(
                    [
                        "verify-attestation",
                        "--attestation",
                        str(attestation),
                        "--public-key",
                        str(public_key),
                        "--json",
                    ]
                )
            self.assertEqual(code, 0)
            document = json.loads(printed.getvalue())
            self.assertIs(document["ok"], True)
            self.assertEqual(document["verified"], "true")

            envelope = json.loads(attestation.read_text(encoding="utf-8"))
            envelope["payload"] = envelope["payload"][:-4] + "AAAA"
            tampered = root / "tampered.dsse.json"
            tampered.write_text(json.dumps(envelope), encoding="utf-8")
            printed = io.StringIO()
            with redirect_stdout(printed):
                code = main(
                    [
                        "verify-attestation",
                        "--attestation",
                        str(tampered),
                        "--public-key",
                        str(public_key),
                        "--json",
                    ]
                )
            self.assertEqual(code, 1)
            self.assertIs(json.loads(printed.getvalue())["ok"], False)

            other = StageStore(root / "other")
            other.stage(self._record())
            printed = io.StringIO()
            with redirect_stdout(printed):
                code = main(
                    [
                        "verify-attestation",
                        "--attestation",
                        str(attestation),
                        "--public-key",
                        str(root / "other" / "issuer" / "ed25519.pub.pem"),
                        "--json",
                    ]
                )
            self.assertEqual(code, 1)
            self.assertIn(
                "dsse_signature_invalid", json.loads(printed.getvalue())["problem"]["evidence"]
            )


if __name__ == "__main__":
    unittest.main()
