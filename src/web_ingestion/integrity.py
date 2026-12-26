"""Ed25519 issuer identity and receipt signatures owned by each stage root."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

KEY_NAME = "ed25519.key"
PUBLIC_NAME = "ed25519.pub.pem"


class IntegrityError(ValueError):
    """A receipt does not carry a valid signature from its stated issuer."""


@dataclass(frozen=True)
class IssuerKey:
    signer: Ed25519PrivateKey
    public_key: Ed25519PublicKey
    key_id: str


def canonical_bytes(record: dict[str, Any]) -> bytes:
    """The exact bytes a receipt signature covers: every field except the signature itself."""
    body = {key: value for key, value in record.items() if key != "signature"}
    return json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )


def key_id(public_key: Ed25519PublicKey) -> str:
    raw = public_key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return hashlib.sha256(raw).hexdigest()


def _issuer(signer: Ed25519PrivateKey) -> IssuerKey:
    public_key = signer.public_key()
    return IssuerKey(signer, public_key, key_id(public_key))


def load_issuer(directory: Path) -> IssuerKey:
    key_path = directory / KEY_NAME
    if not key_path.is_file():
        raise IntegrityError("issuer_key_missing")
    loaded = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
    if not isinstance(loaded, Ed25519PrivateKey):
        raise IntegrityError("issuer_key_not_ed25519")
    return _issuer(loaded)


def _write_public(directory: Path, issuer: IssuerKey) -> None:
    path = directory / PUBLIC_NAME
    if not path.exists():
        path.write_bytes(
            issuer.public_key.public_bytes(
                serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
            )
        )


def load_or_create_issuer(directory: Path) -> IssuerKey:
    try:
        issuer = load_issuer(directory)
    except IntegrityError as exc:
        if str(exc) != "issuer_key_missing":
            raise
    else:
        _write_public(directory, issuer)
        return issuer
    directory.mkdir(parents=True, exist_ok=True)
    generated = Ed25519PrivateKey.generate()
    issuer = _issuer(generated)
    try:
        descriptor = os.open(directory / KEY_NAME, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        issuer = load_issuer(directory)
        _write_public(directory, issuer)
        return issuer
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(
            generated.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )
    _write_public(directory, issuer)
    return issuer


def load_public_key(path: Path) -> Ed25519PublicKey:
    try:
        key = serialization.load_pem_public_key(path.read_bytes())
    except (OSError, ValueError) as exc:
        raise IntegrityError(f"public_key_unreadable:{type(exc).__name__}") from exc
    if not isinstance(key, Ed25519PublicKey):
        raise IntegrityError("public_key_not_ed25519")
    return key


def sign_record(record: dict[str, Any], issuer: IssuerKey) -> dict[str, Any]:
    signed = {key: value for key, value in record.items() if key != "signature"}
    signed["issuer_key_id"] = issuer.key_id
    signed["signature"] = issuer.signer.sign(canonical_bytes(signed)).hex()
    return signed


def verify_record(record: dict[str, Any], public_key: Ed25519PublicKey) -> None:
    signature = record.get("signature")
    stated = record.get("issuer_key_id")
    if not isinstance(signature, str) or not isinstance(stated, str):
        raise IntegrityError("unsigned_receipt")
    if key_id(public_key) != stated:
        raise IntegrityError("issuer_key_mismatch")
    try:
        public_key.verify(bytes.fromhex(signature), canonical_bytes(record))
    except (InvalidSignature, ValueError) as exc:
        raise IntegrityError("signature_invalid") from exc
