import copy
import unittest


class SchemaContractTests(unittest.TestCase):
    def stage_receipt(self):
        return {
            "candidate": "trafilatura",
            "request_id": "a" * 24,
            "workload_id": "static-example-domain",
            "purpose": "test schema validation",
            "route": "trafilatura",
            "requested_url": "https://example.com/",
            "final_url": "https://example.com/",
            "source_url": "https://example.com/",
            "content_sha256": "a" * 64,
            "status": "success",
            "content_type": "text/html",
            "fetched_at": "2026-07-14T00:00:00+00:00",
            "parser_version": "trafilatura@m2",
            "robots_decision": "allowed",
            "robots_reason": "robots_allowed",
            "robots_sha256": "b" * 64,
            "crawl_delay_seconds": 0.0,
            "content_signal": {"signal": "ai-input", "value": "yes", "decision": "allowed"},
            "tdm_reservation": {"value": "0", "source": "file", "decision": "allowed"},
            "tdm_sha256": "f" * 64,
            "policy_decision": "admitted",
            "policy_reason": "authorized_workload:static-example-domain",
            "policy_version": "c" * 64,
            "redirect_chain": ["https://example.com/"],
            "dedupe_decision": "unique",
            "budget": {"max_pages": 1, "timeout_seconds": 30},
            "page_index": 0,
            "pages_discovered": 1,
            "quality": {"characters": 12, "title_present": False, "discovered_count": 1},
            "issuer_key_id": "d" * 64,
            "signature": "e" * 128,
            "promotion_state": "staged",
            "staged_at": "2026-07-14T00:00:00+00:00",
        }

    def test_stage_schema_accepts_a_redacted_receipt(self):
        from web_ingestion.schema import validate_named

        self.assertEqual(validate_named(self.stage_receipt(), "stage-receipt"), [])

    def test_stage_schema_rejects_an_invalid_raw_body_digest(self):
        from web_ingestion.schema import validate_named

        invalid = copy.deepcopy(self.stage_receipt())
        invalid["raw_body_sha256"] = "not-a-digest"
        errors = validate_named(invalid, "stage-receipt")
        self.assertTrue(any("raw_body_sha256" in error for error in errors), errors)
        self.assertEqual(validate_named(self.stage_receipt(), "stage-receipt"), [])

    def test_promotion_schema_rejects_an_invalid_raw_body_digest(self):
        from web_ingestion.schema import validate_named

        promoted = copy.deepcopy(self.stage_receipt())
        promoted["promotion_state"] = "promoted"
        promoted["promoted_at"] = "2026-07-14T00:00:00+00:00"
        self.assertEqual(validate_named(promoted, "promotion-receipt"), [])
        promoted["raw_body_sha256"] = "not-a-digest"
        errors = validate_named(promoted, "promotion-receipt")
        self.assertTrue(any("raw_body_sha256" in error for error in errors), errors)

    def test_stage_schema_rejects_a_content_signal_outside_the_contract(self):
        from web_ingestion.schema import validate_named

        invalid = copy.deepcopy(self.stage_receipt())
        invalid["content_signal"] = {"signal": "ai-input", "value": "maybe", "decision": "allowed"}
        errors = validate_named(invalid, "stage-receipt")
        self.assertTrue(any("content_signal" in error for error in errors), errors)

    def test_stage_schema_rejects_a_refused_content_signal_decision(self):
        from web_ingestion.schema import validate_named

        invalid = copy.deepcopy(self.stage_receipt())
        invalid["content_signal"]["decision"] = "refused"
        errors = validate_named(invalid, "stage-receipt")
        self.assertTrue(any("constant" in error for error in errors), errors)

    def test_stage_schema_rejects_a_tdm_reservation_outside_the_contract(self):
        from web_ingestion.schema import validate_named

        invalid = copy.deepcopy(self.stage_receipt())
        invalid["tdm_reservation"]["value"] = "reserved"
        errors = validate_named(invalid, "stage-receipt")
        self.assertTrue(any("tdm_reservation" in error for error in errors), errors)
        invalid = copy.deepcopy(self.stage_receipt())
        invalid["tdm_reservation"]["source"] = "policy"
        errors = validate_named(invalid, "stage-receipt")
        self.assertTrue(any("tdm_reservation" in error for error in errors), errors)

    def test_stage_and_promotion_schemas_reject_a_refused_tdm_decision(self):
        from web_ingestion.schema import validate_named

        invalid = copy.deepcopy(self.stage_receipt())
        invalid["tdm_reservation"]["decision"] = "refused"
        errors = validate_named(invalid, "stage-receipt")
        self.assertTrue(any("constant" in error for error in errors), errors)
        promoted = copy.deepcopy(self.stage_receipt())
        promoted["promotion_state"] = "promoted"
        promoted["promoted_at"] = "2026-07-14T00:00:00+00:00"
        promoted["tdm_reservation"]["decision"] = "refused"
        errors = validate_named(promoted, "promotion-receipt")
        self.assertTrue(any("constant" in error for error in errors), errors)

    def test_stage_schema_rejects_an_invalid_tdm_digest(self):
        from web_ingestion.schema import validate_named

        invalid = copy.deepcopy(self.stage_receipt())
        invalid["tdm_sha256"] = "not-a-digest"
        errors = validate_named(invalid, "stage-receipt")
        self.assertTrue(any("tdm_sha256" in error for error in errors), errors)

    def test_refusal_schema_accepts_the_tdm_stages(self):
        from web_ingestion.schema import validate_named

        base = {
            "refusal_id": "a" * 24,
            "requested_url_sha256": "b" * 64,
            "purpose": "test schema validation",
            "mode": "static",
            "reason": "tdm_reserved:file",
            "decided_at": "2026-12-28T00:00:00+00:00",
            "policy_version": "c" * 64,
            "issuer_key_id": "d" * 64,
            "signature": "e" * 128,
        }
        for stage in ("tdm", "page_tdm"):
            self.assertEqual(validate_named({**base, "stage": stage}, "refusal-receipt"), [])

    def test_policy_schema_requires_the_tdm_declaration(self):
        import json
        from pathlib import Path

        from web_ingestion.schema import validate_named

        policy_path = Path(__file__).resolve().parents[2] / "system/policies/ingestion-policy.json"
        policy = json.loads(policy_path.read_text(encoding="utf-8"))
        self.assertEqual(validate_named(policy, "ingestion-policy"), [])
        del policy["tdm"]
        errors = validate_named(policy, "ingestion-policy")
        self.assertTrue(any("tdm" in error for error in errors), errors)

    def test_refusal_schema_accepts_the_content_signal_stages(self):
        from web_ingestion.schema import validate_named

        base = {
            "refusal_id": "a" * 24,
            "requested_url_sha256": "b" * 64,
            "purpose": "test schema validation",
            "mode": "static",
            "reason": "content_signal_disallow:ai-input",
            "decided_at": "2026-12-28T00:00:00+00:00",
            "policy_version": "c" * 64,
            "issuer_key_id": "d" * 64,
            "signature": "e" * 128,
        }
        for stage in ("content_signal", "page_content_signal"):
            self.assertEqual(validate_named({**base, "stage": stage}, "refusal-receipt"), [])

    def test_refusal_schema_accepts_the_hop_robots_stages(self):
        from web_ingestion.schema import validate_named

        base = {
            "refusal_id": "a" * 24,
            "requested_url_sha256": "b" * 64,
            "purpose": "test schema validation",
            "mode": "static",
            "reason": "robots_disallow",
            "decided_at": "2026-12-29T00:00:00+00:00",
            "policy_version": "c" * 64,
            "issuer_key_id": "d" * 64,
            "signature": "e" * 128,
        }
        stages = ("hop_robots", "hop_content_signal", "final_robots", "final_content_signal")
        for stage in stages:
            self.assertEqual(validate_named({**base, "stage": stage}, "refusal-receipt"), [])

    def test_stage_schema_rejects_unknown_top_level_fields(self):
        from web_ingestion.schema import validate_named

        invalid = copy.deepcopy(self.stage_receipt())
        invalid["unexpected"] = "value"
        errors = validate_named(invalid, "stage-receipt")
        self.assertTrue(any("unexpected field" in error for error in errors), errors)

    def test_stage_schema_recursively_rejects_body_like_fields(self):
        from web_ingestion.schema import validate_named

        invalid = copy.deepcopy(self.stage_receipt())
        invalid["quality"]["markdown"] = "must never persist"
        errors = validate_named(invalid, "stage-receipt")
        self.assertTrue(any("forbidden recursive key" in error for error in errors), errors)

    def test_bridge_schema_requires_a_null_default_sink(self):
        from web_ingestion.schema import validate_named

        valid = {
            "bridge_state": "prepared",
            "prepared_at": "2026-07-14T00:00:00+00:00",
            "promotion_receipt": "receipt.json",
            "content_sha256": "a" * 64,
            "source_url": "https://example.com/",
            "purpose": "test schema validation",
            "sink": None,
        }
        self.assertEqual(validate_named(valid, "bridge-manifest"), [])
        valid["sink"] = "direct-rag"
        self.assertTrue(validate_named(valid, "bridge-manifest"))

    def test_validate_schemas_renders_a_schema_load_failure_as_a_refusal(self):
        import importlib.util
        import io
        import json
        from contextlib import redirect_stderr, redirect_stdout
        from pathlib import Path
        from unittest import mock

        root = Path(__file__).resolve().parents[2]
        spec = importlib.util.spec_from_file_location(
            "validate_schemas", root / "tools" / "ci" / "validate_schemas.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        stdout = io.StringIO()
        with (
            mock.patch.object(module, "load_named_schema", side_effect=ValueError("bad schema")),
            redirect_stderr(io.StringIO()),
            redirect_stdout(stdout),
        ):
            self.assertEqual(module.main(), 1)
        document = json.loads(stdout.getvalue())
        self.assertEqual(list(document), ["schema_version", "ok", "problem"])
        self.assertIn("cannot validate against", document["problem"]["evidence"])


if __name__ == "__main__":
    unittest.main()
