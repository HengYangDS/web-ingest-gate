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
