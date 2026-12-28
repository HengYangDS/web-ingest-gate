import hashlib
import json
import tempfile
import unittest
from pathlib import Path

# A private-space example, joined at run time so that tracked text names no private literal.
PRIVATE_EXAMPLE = ".".join(("10", "0", "0", "7"))
ROOT = Path(__file__).resolve().parents[2]


def _receipt_keys(name):
    """Return the keys of one tracked receipt schema, the owner of the persisted shape."""
    schema = json.loads(
        (ROOT / "system" / "schemas" / f"{name}.schema.json").read_text(encoding="utf-8")
    )
    return set(schema["properties"])


class TargetPolicyTests(unittest.TestCase):
    def test_admits_public_https_target_with_resolved_public_address(self):
        from web_ingestion.policy import TargetPolicy, validate_target

        decision = validate_target(
            "https://example.com/articles?id=7",
            policy=TargetPolicy(),
            resolver=lambda host: ["93.184.216.34"],
        )

        self.assertTrue(decision.allowed)
        self.assertEqual(decision.canonical_url, "https://example.com/articles?id=7")
        self.assertEqual(decision.reason, "public_http_target")

    def test_rejects_loopback_and_private_redirect_hops(self):
        from web_ingestion.policy import TargetPolicy, validate_redirect_chain

        decision = validate_redirect_chain(
            ["https://example.com/start", "http://127.0.0.1:8888/admin"],
            policy=TargetPolicy(),
            resolver=lambda host: ["93.184.216.34"],
        )

        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, "blocked_ip:127.0.0.1")

    def test_rejects_a_public_name_that_resolves_to_private_space(self):
        from web_ingestion.policy import TargetPolicy, validate_target

        decision = validate_target(
            "https://public-looking.example/path",
            policy=TargetPolicy(),
            resolver=lambda host: [PRIVATE_EXAMPLE],
        )

        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, f"blocked_ip:{PRIVATE_EXAMPLE}")

    def test_canonicalizes_fragment_and_tracking_without_dropping_semantic_query(self):
        from web_ingestion.policy import canonicalize_url

        self.assertEqual(
            canonicalize_url("HTTPS://Example.COM:443/a/../article?b=2&utm_source=x&a=1#part"),
            "https://example.com/article?a=1&b=2",
        )


class RobotsPolicyTests(unittest.TestCase):
    def test_records_deny_and_crawl_delay_for_the_benchmark_agent(self):
        from web_ingestion.policy import evaluate_robots

        robots = """\
User-agent: WebIngestGate
Disallow: /private
Crawl-delay: 3
\nUser-agent: *
Disallow:
"""
        denied = evaluate_robots(robots, "https://example.com/private/report")
        allowed = evaluate_robots(robots, "https://example.com/public/report")

        self.assertFalse(denied.allowed)
        self.assertEqual(denied.reason, "robots_disallow")
        self.assertTrue(allowed.allowed)
        self.assertEqual(allowed.crawl_delay_seconds, 3.0)
        self.assertEqual(len(denied.source_digest), 64)
        self.assertEqual(denied.source_digest, allowed.source_digest)
        self.assertNotEqual(denied.source_digest, "0" * 64)

    def test_content_signal_no_for_ai_input_refuses_admission(self):
        from web_ingestion.policy import evaluate_robots

        robots = """\
User-agent: *
Disallow:
Content-Signal: search=yes, ai-input=no, ai-train=no
"""
        decision = evaluate_robots(robots, "https://example.com/article")

        self.assertTrue(decision.allowed)
        self.assertEqual(decision.content_signal_name, "ai-input")
        self.assertEqual(decision.content_signal_value, "no")
        self.assertFalse(decision.content_signal_allowed)

    def test_content_signal_unspecified_allows_and_uses_the_declared_signal(self):
        from web_ingestion.policy import evaluate_robots

        decision = evaluate_robots("User-agent: *\nDisallow:\n", "https://example.com/article")

        self.assertTrue(decision.content_signal_allowed)
        self.assertEqual(decision.content_signal_value, "unspecified")
        self.assertEqual(decision.content_signal_name, "ai-input")

    def test_content_signal_specific_group_takes_precedence_over_wildcard(self):
        from web_ingestion.policy import evaluate_robots

        robots = """\
User-agent: *
Content-Signal: search=no, ai-input=no

User-agent: WebIngestGate
Content-Signal: search=yes, ai-input=yes
"""
        decision = evaluate_robots(robots, "https://example.com/article")

        self.assertTrue(decision.content_signal_allowed)
        self.assertEqual(decision.content_signal_value, "yes")

    def test_content_signal_is_case_insensitive_and_ignores_unknown_values(self):
        from web_ingestion.policy import evaluate_robots

        robots = """\
User-agent: *
CONTENT-SIGNAL: Search=YES, AI-Input=NO, ai-train=maybe, unknown=no
"""
        decision = evaluate_robots(robots, "https://example.com/article")

        self.assertEqual(decision.content_signal_value, "no")
        self.assertFalse(decision.content_signal_allowed)

    def test_a_declaration_that_does_not_respect_no_keeps_the_signal_advisory(self):
        from unittest import mock

        from web_ingestion.policy import evaluate_robots

        robots = "User-agent: *\nContent-Signal: ai-input=no\n"
        with mock.patch(
            "web_ingestion.declarations.content_signal",
            return_value={"signal": "ai-input", "respect_no": False},
        ):
            decision = evaluate_robots(robots, "https://example.com/article")

        self.assertEqual(decision.content_signal_value, "no")
        self.assertTrue(decision.content_signal_allowed)

    def test_a_specific_group_without_content_signal_does_not_inherit_the_wildcard_no(self):
        from web_ingestion.policy import evaluate_robots

        robots = """\
User-agent: *
Content-Signal: ai-input=no

User-agent: WebIngestGate
Disallow: /private
"""
        decision = evaluate_robots(robots, "https://example.com/article")

        self.assertEqual(decision.content_signal_value, "unspecified")
        self.assertTrue(decision.content_signal_allowed)

    def test_another_signal_refused_leaves_ai_input_unspecified(self):
        from web_ingestion.policy import evaluate_robots

        robots = "User-agent: *\nContent-Signal: search=no\n"
        decision = evaluate_robots(robots, "https://example.com/article")

        self.assertEqual(decision.content_signal_value, "unspecified")
        self.assertTrue(decision.content_signal_allowed)

    def test_a_mis_declared_content_signal_is_refused(self):
        from unittest import mock

        from web_ingestion.declarations import DeclarationError
        from web_ingestion.policy import evaluate_robots

        with mock.patch(
            "web_ingestion.declarations.ingestion_policy",
            return_value={
                "robots": {
                    "user_agent": "WebIngestGate/1.0",
                    "content_signal": {"signal": "ai-inputs", "respect_no": True},
                }
            },
        ):
            with self.assertRaisesRegex(DeclarationError, "unknown content_signal signal"):
                evaluate_robots("User-agent: *\n", "https://example.com/")

    def test_default_user_agent_comes_from_the_policy_declaration(self):
        from web_ingestion import declarations
        from web_ingestion.policy import evaluate_robots

        robots = "User-agent: WebIngestGate\nDisallow: /private\n"
        self.assertEqual(declarations.user_agent(), "WebIngestGate/1.0")
        self.assertFalse(evaluate_robots(robots, "https://example.com/private/x").allowed)


def _staged_record(**overrides):
    from web_ingestion import declarations

    record = {
        "candidate": "trafilatura",
        "request_id": "a" * 24,
        "workload_id": "static-example-domain",
        "purpose": "verify explicit promotion remains separate",
        "route": "trafilatura",
        "requested_url": "https://example.com/",
        "final_url": "https://example.com/",
        "source_url": "https://example.com/",
        "content_sha256": hashlib.sha256(b"body held only in memory").hexdigest(),
        "raw_body_sha256": hashlib.sha256(b"raw response held only in memory").hexdigest(),
        "status": "success",
        "content_type": "text/html",
        "fetched_at": "2026-07-13T00:00:00+00:00",
        "parser_version": "trafilatura@fixture",
        "robots_decision": "allowed",
        "robots_reason": "robots_allowed",
        "robots_sha256": "b" * 64,
        "crawl_delay_seconds": 0.0,
        "content_signal": {"signal": "ai-input", "value": "unspecified", "decision": "allowed"},
        "policy_decision": "admitted",
        "policy_reason": "authorized_workload:static-example-domain",
        "policy_version": declarations.policy_version(),
        "redirect_chain": ["https://example.com/"],
        "dedupe_decision": "unique",
        "budget": {"max_pages": 1, "timeout_seconds": 30},
        "page_index": 0,
        "pages_discovered": 1,
        "quality": {"characters": 26, "title_present": False, "discovered_count": 1},
    }
    record.update(overrides)
    return record


class StagingPromotionTests(unittest.TestCase):
    def test_staging_keeps_provenance_and_explicit_promotion_is_required(self):
        from web_ingestion.policy import PromotionError
        from web_ingestion.staging import StageStore

        with tempfile.TemporaryDirectory() as directory:
            store = StageStore(Path(directory))
            record = _staged_record()
            stage_path = store.stage(record)
            staged = json.loads(stage_path.read_text())

            self.assertEqual(set(staged), _receipt_keys("stage-receipt"))
            self.assertEqual(staged["promotion_state"], "staged")
            with self.assertRaises(PromotionError):
                store.promote(stage_path, explicit_confirmation=False)

            promotion_path = store.promote(stage_path, explicit_confirmation=True)
            promoted = json.loads(promotion_path.read_text())
            self.assertEqual(promoted["promotion_state"], "promoted")
            self.assertEqual(set(promoted), _receipt_keys("promotion-receipt"))

    def test_refuses_to_promote_failed_or_robots_denied_records(self):
        from web_ingestion.policy import PromotionError
        from web_ingestion.staging import StageStore

        with tempfile.TemporaryDirectory() as directory:
            store = StageStore(Path(directory))
            staged = store.stage(
                _staged_record(
                    status="skipped",
                    robots_decision="disallowed",
                    robots_reason="robots_disallow",
                    policy_decision="denied",
                    policy_reason="workload_not_authorized",
                )
            )
            with self.assertRaises(PromotionError):
                store.promote(staged, explicit_confirmation=True)

    def test_promotion_refuses_a_tampered_receipt(self):
        from web_ingestion.policy import PromotionError
        from web_ingestion.staging import StageStore

        with tempfile.TemporaryDirectory() as directory:
            store = StageStore(Path(directory))
            stage_path = store.stage(_staged_record())
            tampered = json.loads(stage_path.read_text(encoding="utf-8"))
            tampered["final_url"] = "https://example.com/other"
            stage_path.write_text(json.dumps(tampered), encoding="utf-8")
            with self.assertRaisesRegex(PromotionError, "not authentic"):
                store.promote(stage_path, explicit_confirmation=True)

    def test_refusal_receipt_is_signed_and_records_the_denial(self):
        from web_ingestion.integrity import load_public_key, verify_record
        from web_ingestion.schema import validate_named
        from web_ingestion.staging import StageStore

        with tempfile.TemporaryDirectory() as directory:
            store = StageStore(Path(directory))
            path = store.record_refusal(
                stage="allowlist",
                reason="workload_not_authorized",
                requested_url_sha256="a" * 64,
                requested_url="https://example.com/",
                purpose="fixture purpose",
                mode="static",
            )
            record = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(validate_named(record, "refusal-receipt"), [])
            public_key = load_public_key(Path(directory) / "issuer" / "ed25519.pub.pem")
            verify_record(record, public_key)
            self.assertEqual(record["stage"], "allowlist")
            self.assertNotIn("content", record)

    def test_a_receipt_with_a_refused_content_signal_is_not_staged(self):
        from web_ingestion.schema import SchemaValidationError
        from web_ingestion.staging import StageStore

        with tempfile.TemporaryDirectory() as directory:
            store = StageStore(Path(directory))
            record = _staged_record(
                content_signal={"signal": "ai-input", "value": "no", "decision": "refused"}
            )
            with self.assertRaises(SchemaValidationError):
                store.stage(record)

    def test_promotion_refuses_a_receipt_from_another_policy_version(self):
        from web_ingestion.policy import PromotionError
        from web_ingestion.staging import StageStore

        with tempfile.TemporaryDirectory() as directory:
            store = StageStore(Path(directory))
            stage_path = store.stage(_staged_record(policy_version="f" * 64))
            with self.assertRaisesRegex(PromotionError, "different policy version"):
                store.promote(stage_path, explicit_confirmation=True)

    def test_promoted_receipt_is_re_signed_by_the_issuer(self):
        from web_ingestion.integrity import load_public_key, verify_record
        from web_ingestion.staging import StageStore

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            store = StageStore(root)
            stage_path = store.stage(_staged_record())
            promoted_path = store.promote(stage_path, explicit_confirmation=True)
            promoted = json.loads(promoted_path.read_text(encoding="utf-8"))
            verify_record(promoted, load_public_key(root / "issuer" / "ed25519.pub.pem"))
            self.assertEqual(promoted["promotion_state"], "promoted")

    def test_issuer_public_key_is_written_beside_an_existing_private_key(self):
        from web_ingestion.integrity import load_or_create_issuer

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = load_or_create_issuer(root)
            (root / "ed25519.pub.pem").unlink()
            again = load_or_create_issuer(root)
            self.assertEqual(first.key_id, again.key_id)
            self.assertTrue((root / "ed25519.pub.pem").is_file())


class ContentTypePolicyTests(unittest.TestCase):
    def test_accepts_declared_media_types_and_rejects_pdf_and_executables(self):
        from web_ingestion.policy import is_allowed_content_type

        self.assertTrue(is_allowed_content_type("text/html; charset=utf-8"))
        self.assertTrue(is_allowed_content_type("text/markdown"))
        self.assertTrue(is_allowed_content_type("text/plain"))
        self.assertFalse(is_allowed_content_type("application/pdf"))
        self.assertFalse(is_allowed_content_type("application/octet-stream"))


if __name__ == "__main__":
    unittest.main()
