"""Stable runtime contracts for Web Ingest Gate."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from . import declarations

MODE_PAGE_LIMITS = declarations.mode_page_limits()
MODES = frozenset(MODE_PAGE_LIMITS)
MAX_PAGES = max(MODE_PAGE_LIMITS.values())
MAX_TIMEOUT_SECONDS = 120.0
MAX_RESPONSE_BYTES = 4 * 1024 * 1024


class IngestionError(ValueError):
    """A request was unsafe, out of policy, or unable to yield a receipt."""


class AdapterError(RuntimeError):
    """An acquisition adapter returned an unsuccessful or malformed response."""


class HopRobotsRefusal(IngestionError):
    """A redirect destination was refused by its robots decision before the request."""


def header_value(headers: Mapping[str, str], name: str) -> str | None:
    """Return the first response header value whose name matches case-insensitively."""
    wanted = name.lower()
    for key, value in headers.items():
        if key.lower() == wanted:
            return value
    return None


@dataclass(frozen=True)
class IngestionRequest:
    url: str
    purpose: str
    mode: str
    max_pages: int
    timeout_seconds: float
    engine: str | None = None

    def __post_init__(self) -> None:
        if not self.purpose.strip():
            raise IngestionError("purpose is required")
        if self.mode not in MODES:
            raise IngestionError(f"mode must be one of {sorted(MODES)}")
        if not 1 <= self.max_pages <= MAX_PAGES:
            raise IngestionError(f"max_pages must be between 1 and {MAX_PAGES}")
        if self.max_pages > MODE_PAGE_LIMITS[self.mode]:
            raise IngestionError(f"max_pages_for_mode:{self.mode}={MODE_PAGE_LIMITS[self.mode]}")
        if not 0 < self.timeout_seconds <= MAX_TIMEOUT_SECONDS:
            raise IngestionError(f"timeout must be between 0 and {MAX_TIMEOUT_SECONDS:g} seconds")


@dataclass(frozen=True)
class RawHttpResponse:
    url: str
    status_code: int
    headers: dict[str, str]
    body: bytes


@dataclass(frozen=True)
class HttpFetch:
    requested_url: str
    final_url: str
    status_code: int
    headers: dict[str, str]
    body: bytes
    redirect_chain: tuple[str, ...]
    hop_headers: tuple[dict[str, str], ...] = ()


@dataclass(frozen=True)
class ExtractedPage:
    """One page returned by an extraction adapter, before admission."""

    content: str
    title: str | None
    final_url: str


@dataclass(frozen=True)
class IngestionOutcome:
    request_id: str
    route: str
    stage_receipts: tuple[Path, ...]
    content: str

    @property
    def stage_receipt(self) -> Path:
        return self.stage_receipts[0]
