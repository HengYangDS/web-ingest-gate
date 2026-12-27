"""Offline in-toto Statement v1 and DSSE envelope mapping for signed receipts."""

from __future__ import annotations

import base64
import binascii
import json
import re
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from .integrity import IntegrityError, IssuerKey, key_id, verify_record

STATEMENT_TYPE = "https://in-toto.io/Statement/v1"
PREDICATE_TYPE = "https://github.com/HengYangDS/web-ingest-gate/attestation/receipt/v1"
PAYLOAD_TYPE = "application/vnd.in-toto+json"


def pre_authentication_encoding(payload_type: str, payload: bytes) -> bytes:
    """The DSSE PAE byte string: DSSEv1 <len(type)> <type> <len(payload)> <payload>."""
    type_bytes = payload_type.encode("utf-8")
    return (
        b"DSSEv1 "
        + str(len(type_bytes)).encode("ascii")
        + b" "
        + type_bytes
        + b" "
        + str(len(payload)).encode("ascii")
        + b" "
        + payload
    )


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )


def statement_for_receipt(receipt: dict[str, Any]) -> dict[str, Any]:
    """Map one receipt to an in-toto Statement whose subject is the extracted content."""
    digest = receipt.get("content_sha256")
    subject_name = receipt.get("final_url")
    if not isinstance(digest, str) or not isinstance(subject_name, str) or not subject_name:
        raise IntegrityError("receipt_not_mappable_to_statement")
    return {
        "_type": STATEMENT_TYPE,
        "subject": [{"name": subject_name, "digest": {"sha256": digest}}],
        "predicateType": PREDICATE_TYPE,
        "predicate": receipt,
    }


def envelope_for_receipt(receipt: dict[str, Any], issuer: IssuerKey) -> dict[str, Any]:
    """Wrap the receipt's statement in a DSSE envelope signed over the PAE."""
    payload = _canonical(statement_for_receipt(receipt))
    signature = issuer.signer.sign(pre_authentication_encoding(PAYLOAD_TYPE, payload))
    return {
        "payloadType": PAYLOAD_TYPE,
        "payload": base64.b64encode(payload).decode("ascii"),
        "signatures": [
            {"keyid": issuer.key_id, "sig": base64.b64encode(signature).decode("ascii")}
        ],
    }


def _decode(value: object, reason: str) -> bytes:
    if not isinstance(value, str):
        raise IntegrityError(reason)
    try:
        return base64.b64decode(value, altchars=b"-_", validate=True)
    except (binascii.Error, ValueError) as exc:
        raise IntegrityError(reason) from exc


def verify_envelope(envelope: object, public_key: Ed25519PublicKey) -> dict[str, Any]:
    """Verify the DSSE signature, the statement shape, the subject digest and the receipt."""
    if not isinstance(envelope, dict) or envelope.get("payloadType") != PAYLOAD_TYPE:
        raise IntegrityError("dsse_envelope_malformed")
    payload = _decode(envelope.get("payload"), "dsse_envelope_malformed")
    signatures = envelope.get("signatures")
    if not isinstance(signatures, list) or not signatures:
        raise IntegrityError("dsse_envelope_malformed")
    pae = pre_authentication_encoding(PAYLOAD_TYPE, payload)
    expected_key = key_id(public_key)
    verified = False
    for entry in signatures:
        if not isinstance(entry, dict) or "sig" not in entry:
            raise IntegrityError("dsse_envelope_malformed")
        if entry.get("keyid") not in (None, expected_key):
            continue
        signature = _decode(entry["sig"], "dsse_envelope_malformed")
        try:
            public_key.verify(signature, pae)
        except InvalidSignature:
            continue
        verified = True
        break
    if not verified:
        raise IntegrityError("dsse_signature_invalid")
    try:
        statement = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IntegrityError("dsse_payload_not_json") from exc
    if not isinstance(statement, dict) or statement.get("_type") != STATEMENT_TYPE:
        raise IntegrityError("statement_type_unsupported")
    if statement.get("predicateType") != PREDICATE_TYPE:
        raise IntegrityError("statement_predicate_type_unsupported")
    subjects = statement.get("subject")
    predicate = statement.get("predicate")
    if not isinstance(subjects, list) or len(subjects) != 1 or not isinstance(predicate, dict):
        raise IntegrityError("statement_malformed")
    subject = subjects[0]
    if not isinstance(subject, dict):
        raise IntegrityError("statement_malformed")
    digest = subject.get("digest")
    name = subject.get("name")
    expected = predicate.get("content_sha256")
    if (
        not isinstance(name, str)
        or not name
        or not isinstance(expected, str)
        or re.fullmatch(r"[0-9a-f]{64}", expected) is None
        or not isinstance(digest, dict)
        or digest.get("sha256") != expected
    ):
        raise IntegrityError("statement_subject_digest_mismatch")
    verify_record(predicate, public_key)
    return statement
