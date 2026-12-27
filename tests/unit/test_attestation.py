import base64
import hashlib
import json
import tempfile
import unittest
from pathlib import Path


def _receipt(issuer):
    from web_ingestion.integrity import sign_record

    record = {
        "final_url": "https://example.com/article",
        "content_sha256": hashlib.sha256(b"fixture content").hexdigest(),
        "status": "success",
        "promotion_state": "staged",
    }
    return sign_record(record, issuer)


def _resign(statement, issuer, *, payload_type):
    from web_ingestion.attestation import pre_authentication_encoding

    payload = json.dumps(
        statement, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    signature = issuer.signer.sign(pre_authentication_encoding(payload_type, payload))
    return {
        "payloadType": payload_type,
        "payload": base64.b64encode(payload).decode("ascii"),
        "signatures": [
            {"keyid": issuer.key_id, "sig": base64.b64encode(signature).decode("ascii")}
        ],
    }


class AttestationTests(unittest.TestCase):
    def test_pae_matches_the_dsse_example(self):
        from web_ingestion.attestation import pre_authentication_encoding

        self.assertEqual(
            pre_authentication_encoding("http://example.com/HelloWorld", b"hello world"),
            b"DSSEv1 29 http://example.com/HelloWorld 11 hello world",
        )

    def test_an_attested_receipt_verifies_and_preserves_the_statement(self):
        from web_ingestion.attestation import envelope_for_receipt, verify_envelope
        from web_ingestion.integrity import load_or_create_issuer

        with tempfile.TemporaryDirectory() as directory:
            issuer = load_or_create_issuer(Path(directory) / "issuer")
            receipt = _receipt(issuer)
            envelope = envelope_for_receipt(receipt, issuer)
            statement = verify_envelope(envelope, issuer.public_key)

        self.assertEqual(envelope["payloadType"], "application/vnd.in-toto+json")
        self.assertEqual(envelope["signatures"][0]["keyid"], issuer.key_id)
        self.assertEqual(statement["_type"], "https://in-toto.io/Statement/v1")
        self.assertEqual(statement["subject"][0]["name"], "https://example.com/article")
        self.assertEqual(statement["subject"][0]["digest"]["sha256"], receipt["content_sha256"])
        self.assertEqual(statement["predicate"], receipt)

    def test_a_tampered_payload_fails_the_dsse_signature(self):
        from web_ingestion.attestation import envelope_for_receipt, verify_envelope
        from web_ingestion.integrity import IntegrityError, load_or_create_issuer

        with tempfile.TemporaryDirectory() as directory:
            issuer = load_or_create_issuer(Path(directory) / "issuer")
            envelope = envelope_for_receipt(_receipt(issuer), issuer)
            payload = json.loads(base64.b64decode(envelope["payload"]))
            payload["predicate"]["status"] = "failed"
            envelope["payload"] = base64.b64encode(json.dumps(payload).encode("utf-8")).decode()
            with self.assertRaisesRegex(IntegrityError, "dsse_signature_invalid"):
                verify_envelope(envelope, issuer.public_key)

    def test_a_re_signed_statement_with_a_tampered_receipt_fails(self):
        from web_ingestion.attestation import PAYLOAD_TYPE, statement_for_receipt, verify_envelope
        from web_ingestion.integrity import IntegrityError, load_or_create_issuer

        with tempfile.TemporaryDirectory() as directory:
            issuer = load_or_create_issuer(Path(directory) / "issuer")
            receipt = _receipt(issuer)
            statement = statement_for_receipt(receipt)
            statement["predicate"] = {**receipt, "status": "failed"}
            envelope = _resign(statement, issuer, payload_type=PAYLOAD_TYPE)
            with self.assertRaisesRegex(IntegrityError, "signature_invalid"):
                verify_envelope(envelope, issuer.public_key)

    def test_a_subject_digest_that_differs_from_the_receipt_is_refused(self):
        from web_ingestion.attestation import PAYLOAD_TYPE, statement_for_receipt, verify_envelope
        from web_ingestion.integrity import IntegrityError, load_or_create_issuer

        with tempfile.TemporaryDirectory() as directory:
            issuer = load_or_create_issuer(Path(directory) / "issuer")
            receipt = _receipt(issuer)
            statement = statement_for_receipt(receipt)
            statement["subject"][0]["digest"]["sha256"] = "0" * 64
            envelope = _resign(statement, issuer, payload_type=PAYLOAD_TYPE)
            with self.assertRaisesRegex(IntegrityError, "statement_subject_digest_mismatch"):
                verify_envelope(envelope, issuer.public_key)

    def test_an_attestation_without_a_subject_digest_is_refused(self):
        from web_ingestion.attestation import PAYLOAD_TYPE, statement_for_receipt, verify_envelope
        from web_ingestion.integrity import IntegrityError, load_or_create_issuer, sign_record

        with tempfile.TemporaryDirectory() as directory:
            issuer = load_or_create_issuer(Path(directory) / "issuer")
            refusal = sign_record({"final_url": "https://example.com/", "stage": "robots"}, issuer)
            statement = {
                "_type": "https://in-toto.io/Statement/v1",
                "subject": [{"name": "https://example.com/", "digest": {}}],
                "predicateType": statement_for_receipt(_receipt(issuer))["predicateType"],
                "predicate": refusal,
            }
            envelope = _resign(statement, issuer, payload_type=PAYLOAD_TYPE)
            with self.assertRaisesRegex(IntegrityError, "statement_subject_digest_mismatch"):
                verify_envelope(envelope, issuer.public_key)

    def test_a_malformed_signature_reports_the_envelope_as_malformed(self):
        from web_ingestion.attestation import envelope_for_receipt, verify_envelope
        from web_ingestion.integrity import IntegrityError, load_or_create_issuer

        with tempfile.TemporaryDirectory() as directory:
            issuer = load_or_create_issuer(Path(directory) / "issuer")
            envelope = envelope_for_receipt(_receipt(issuer), issuer)
            envelope["signatures"][0]["sig"] = "not base64!"
            with self.assertRaisesRegex(IntegrityError, "dsse_envelope_malformed"):
                verify_envelope(envelope, issuer.public_key)

    def test_unsupported_statement_and_predicate_types_are_refused(self):
        from web_ingestion.attestation import (
            PAYLOAD_TYPE,
            STATEMENT_TYPE,
            statement_for_receipt,
            verify_envelope,
        )
        from web_ingestion.integrity import IntegrityError, load_or_create_issuer

        with tempfile.TemporaryDirectory() as directory:
            issuer = load_or_create_issuer(Path(directory) / "issuer")
            receipt = _receipt(issuer)
            statement = statement_for_receipt(receipt)
            statement["_type"] = "https://in-toto.io/Statement/v0"
            with self.assertRaisesRegex(IntegrityError, "statement_type_unsupported"):
                verify_envelope(
                    _resign(statement, issuer, payload_type=PAYLOAD_TYPE), issuer.public_key
                )
            statement = statement_for_receipt(receipt)
            statement["predicateType"] = "https://example.com/other/v1"
            with self.assertRaisesRegex(IntegrityError, "statement_predicate_type_unsupported"):
                verify_envelope(
                    _resign(statement, issuer, payload_type=PAYLOAD_TYPE), issuer.public_key
                )

    def test_a_foreign_keyid_signature_is_skipped_when_a_valid_one_follows(self):
        from web_ingestion.attestation import envelope_for_receipt, verify_envelope
        from web_ingestion.integrity import load_or_create_issuer

        with tempfile.TemporaryDirectory() as directory:
            issuer = load_or_create_issuer(Path(directory) / "issuer")
            envelope = envelope_for_receipt(_receipt(issuer), issuer)
            envelope["signatures"].insert(
                0, {"keyid": "0" * 64, "sig": envelope["signatures"][0]["sig"]}
            )
            statement = verify_envelope(envelope, issuer.public_key)
            self.assertEqual(statement["predicate"]["status"], "success")
            envelope["signatures"] = [dict(envelope["signatures"][1], keyid=None)]
            self.assertEqual(
                verify_envelope(envelope, issuer.public_key)["_type"], statement["_type"]
            )
