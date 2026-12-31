"""Filesystem-only receipt staging, signing and explicit promotion."""

from __future__ import annotations

import hashlib
import json
import secrets
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from . import declarations
from .integrity import (
    IntegrityError,
    load_issuer,
    load_or_create_issuer,
    sign_record,
    verify_record,
)
from .policy import (
    FORBIDDEN_PERSISTENCE_FIELDS,
    STAGE_OPERATIONAL_FIELDS,
    STAGE_REQUIRED_FIELDS,
    PromotionError,
    is_allowed_content_type,
    safe_reason,
)
from .schema import require_valid_named


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def receipt_kind(document: dict[str, Any]) -> str:
    """Name the tracked receipt schema a verified document is: staged, promoted or refusal."""
    if "refusal_id" in document:
        return "refusal"
    state = document.get("promotion_state")
    if state in ("staged", "promoted"):
        return state
    raise IntegrityError("receipt_kind_unknown")


def validate_stage_record(record: dict[str, object]) -> None:
    missing = sorted(STAGE_REQUIRED_FIELDS - record.keys())
    if missing:
        raise PromotionError(f"stage record missing fields: {', '.join(missing)}")
    forbidden = sorted(FORBIDDEN_PERSISTENCE_FIELDS & record.keys())
    if forbidden:
        raise PromotionError(f"stage record has forbidden fields: {', '.join(forbidden)}")
    digest = record.get("content_sha256")
    if (
        not isinstance(digest, str)
        or len(digest) != 64
        or any(char not in "0123456789abcdef" for char in digest)
    ):
        raise PromotionError("stage record needs a lowercase SHA-256 content digest")
    if "route" in record:
        operational_missing = sorted(STAGE_OPERATIONAL_FIELDS - record.keys())
        if operational_missing:
            raise PromotionError(
                f"operational stage record missing fields: {', '.join(operational_missing)}"
            )
        if not isinstance(record.get("purpose"), str) or not str(record["purpose"]).strip():
            raise PromotionError("operational stage record needs a non-empty purpose")


def record_request_refusal(
    stage_root: Path | None,
    request: Any,
    stage: str,
    reason: str,
    *,
    workload_id: str | None = None,
    public_target: bool = False,
    page_url: str | None = None,
    public_page: bool = False,
) -> None:
    """Write one refusal receipt for a request; no target URL enters it unless validated public."""
    if stage_root is None:
        return
    options: dict[str, Any] = {}
    if public_target:
        options["requested_url"] = request.url
    if page_url is not None:
        options["page_url_sha256"] = hashlib.sha256(page_url.encode("utf-8")).hexdigest()
        if public_page:
            options["page_url"] = page_url
    StageStore(stage_root).record_refusal(
        stage=stage,
        reason=safe_reason(reason),
        requested_url_sha256=hashlib.sha256(request.url.encode("utf-8")).hexdigest(),
        purpose=request.purpose,
        mode=request.mode,
        workload_id=workload_id,
        **options,
    )


class StageStore:
    """A filesystem-only staging ledger with signed receipts and explicit, non-RAG promotion."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.staging_dir = root / "staging"
        self.promotion_dir = root / "promoted"
        self.refusal_dir = root / "refusals"
        self.issuer_dir = root / "issuer"

    def _write(self, path: Path, record: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    def has_duplicate(self, digest: str) -> bool:
        for path in self.staging_dir.glob("*.json") if self.staging_dir.exists() else ():
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
            except OSError, json.JSONDecodeError:
                continue
            if record.get("content_sha256") == digest:
                return True
        return False

    def stage(self, record: dict[str, Any]) -> Path:
        validate_stage_record(record)
        persisted = dict(record)
        persisted["promotion_state"] = "staged"
        persisted["staged_at"] = utc_now()
        persisted = sign_record(persisted, load_or_create_issuer(self.issuer_dir))
        require_valid_named(persisted, "stage-receipt")
        normalized = json.dumps(
            persisted, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        )
        path = self.staging_dir / f"{hashlib.sha256(normalized.encode('utf-8')).hexdigest()}.json"
        self._write(path, persisted)
        return path

    def record_refusal(
        self,
        *,
        stage: str,
        reason: str,
        requested_url_sha256: str,
        purpose: str,
        mode: str,
        requested_url: str | None = None,
        workload_id: str | None = None,
        page_url: str | None = None,
        page_url_sha256: str | None = None,
    ) -> Path:
        """Write a signed refusal receipt; an unvalidated target is kept only as a digest."""
        record: dict[str, Any] = {
            "refusal_id": secrets.token_hex(12),
            "requested_url_sha256": requested_url_sha256,
            "purpose": purpose.strip(),
            "mode": mode,
            "stage": stage,
            "reason": reason,
            "decided_at": utc_now(),
            "policy_version": declarations.policy_version(),
        }
        if requested_url is not None:
            record["requested_url"] = requested_url
        if workload_id is not None:
            record["workload_id"] = workload_id
        if page_url_sha256 is not None:
            record["page_url_sha256"] = page_url_sha256
        if page_url is not None:
            record["page_url"] = page_url
        record = sign_record(record, load_or_create_issuer(self.issuer_dir))
        require_valid_named(record, "refusal-receipt")
        path = self.refusal_dir / f"{record['refusal_id']}.json"
        self._write(path, record)
        return path

    def promote(self, stage_path: Path, *, explicit_confirmation: bool) -> Path:
        if not explicit_confirmation:
            raise PromotionError("explicit confirmation is required for promotion")
        try:
            record = json.loads(stage_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise PromotionError(f"cannot read staged record: {type(exc).__name__}") from exc
        if not isinstance(record, dict):
            raise PromotionError("staged record must be a JSON object")
        validate_stage_record(record)
        issuer = load_issuer(self.issuer_dir)
        try:
            verify_record(record, issuer.public_key)
        except IntegrityError as exc:
            raise PromotionError(f"staged receipt is not authentic: {exc}") from exc
        if record.get("promotion_state") != "staged":
            raise PromotionError("only staged records may be promoted")
        if record.get("status") != "success":
            raise PromotionError("only successful records may be promoted")
        if record.get("dedupe_decision") == "duplicate":
            raise PromotionError("duplicate content may not be promoted")
        if record.get("policy_decision") != "admitted":
            raise PromotionError("policy must admit the record before promotion")
        if record.get("robots_decision") != "allowed":
            raise PromotionError("robots policy must allow the record before promotion")
        content_signal = record.get("content_signal")
        if not isinstance(content_signal, dict) or content_signal.get("decision") != "allowed":
            raise PromotionError("content signal policy must allow the record before promotion")
        tdm_reservation = record.get("tdm_reservation")
        if not isinstance(tdm_reservation, dict) or tdm_reservation.get("decision") != "allowed":
            raise PromotionError("tdm reservation policy must allow the record before promotion")
        if record.get("policy_version") != declarations.policy_version():
            raise PromotionError("receipt was decided under a different policy version")
        if not is_allowed_content_type(str(record.get("content_type"))):
            raise PromotionError("content type is not eligible for promotion")
        record["promotion_state"] = "promoted"
        record["promoted_at"] = utc_now()
        record = sign_record(record, issuer)
        require_valid_named(record, "promotion-receipt")
        output = self.promotion_dir / stage_path.name
        self._write(output, record)
        return output
