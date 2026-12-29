"""Single runtime reader for the reviewed policy, routing and authorized-workload declarations."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
POLICY_PATH = ROOT / "system" / "policies" / "ingestion-policy.json"
ROUTING_PATH = ROOT / "system" / "projections" / "routing.json"
WORKLOADS_PATH = ROOT / "system" / "policies" / "authorized-workloads.json"


class DeclarationError(RuntimeError):
    """A reviewed declaration is missing or malformed."""


def _load(path: Path) -> dict[str, Any]:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise DeclarationError(f"cannot read declaration {path.name}: {exc}") from exc
    if not isinstance(document, dict):
        raise DeclarationError(f"declaration is not an object: {path.name}")
    return document


def ingestion_policy(path: Path = POLICY_PATH) -> dict[str, Any]:
    return _load(path)


def routing(path: Path = ROUTING_PATH) -> dict[str, Any]:
    return _load(path)


def authorized_workloads(path: Path = WORKLOADS_PATH) -> dict[str, dict[str, Any]]:
    document = _load(path)
    workloads = document.get("workloads")
    if not isinstance(workloads, list):
        raise DeclarationError("authorized workloads declaration has no workload list")
    return {str(item["id"]): item for item in workloads if isinstance(item, dict)}


def user_agent() -> str:
    return str(ingestion_policy()["robots"]["user_agent"])


def respect_crawl_delay() -> bool:
    robots = ingestion_policy().get("robots")
    value = robots.get("respect_crawl_delay") if isinstance(robots, dict) else None
    if not isinstance(value, bool):
        raise DeclarationError("robots respect_crawl_delay must be a boolean")
    return value


CONTENT_SIGNAL_NAMES = frozenset({"search", "ai-input", "ai-train"})


def content_signal() -> dict[str, Any]:
    declaration = ingestion_policy()["robots"].get("content_signal")
    if not isinstance(declaration, dict):
        raise DeclarationError("ingestion policy declares no content_signal policy")
    signal = declaration.get("signal")
    respect_no = declaration.get("respect_no")
    if not isinstance(signal, str) or signal not in CONTENT_SIGNAL_NAMES:
        raise DeclarationError(f"unknown content_signal signal: {signal!r}")
    if not isinstance(respect_no, bool):
        raise DeclarationError("content_signal respect_no must be a boolean")
    return {"signal": signal, "respect_no": respect_no}


def tdm() -> dict[str, Any]:
    declaration = ingestion_policy().get("tdm")
    if not isinstance(declaration, dict):
        raise DeclarationError("ingestion policy declares no tdm policy")
    respect = declaration.get("respect_reservation")
    if not isinstance(respect, bool):
        raise DeclarationError("tdm respect_reservation must be a boolean")
    return {"respect_reservation": respect}


def allowed_media_types() -> frozenset[str]:
    return frozenset(str(item) for item in ingestion_policy()["content"]["allowed_media_types"])


def allowed_schemes() -> frozenset[str]:
    return frozenset(str(item) for item in ingestion_policy()["network"]["allowed_schemes"])


def mode_routes() -> dict[str, str]:
    return {str(mode): str(entry["route"]) for mode, entry in routing()["modes"].items()}


def mode_page_limits() -> dict[str, int]:
    return {str(mode): int(entry["max_pages"]) for mode, entry in routing()["modes"].items()}


def policy_version() -> str:
    """Digest of the three reviewed declarations that decide one admission."""
    documents = {
        "policy": ingestion_policy(),
        "routing": routing(),
        "workloads": authorized_workloads(),
    }
    canonical = json.dumps(documents, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
