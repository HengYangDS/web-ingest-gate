"""TDM Reservation Protocol evaluation for admission."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from html.parser import HTMLParser
from urllib.parse import urlsplit

from . import declarations
from .contracts import header_value
from .policy import canonicalize_url


@dataclass(frozen=True)
class TdmSource:
    text: str
    digest: str


@dataclass(frozen=True)
class TdmDecision:
    allowed: bool
    value: str
    source: str
    source_digest: str = ""


_TDM_UNRESERVED = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~")
_TDM_PERCENT = re.compile(r"%([0-9A-Fa-f]{2})")


def _tdm_normalize_path(path: str) -> str:
    def replace(match: re.Match[str]) -> str:
        char = chr(int(match.group(1), 16))
        return char if char in _TDM_UNRESERVED else f"%{match.group(1).upper()}"

    return _TDM_PERCENT.sub(replace, path)


def _tdm_pattern_matches(pattern: str, path: str) -> bool:
    anchored = pattern.endswith("$")
    body = pattern[:-1] if anchored else pattern
    tokens: list[str] = []
    index = 0
    while index < len(body):
        char = body[index]
        if char == "%" and _TDM_PERCENT.match(body, index):
            escape = body[index + 1 : index + 3]
            tokens.append(re.escape(chr(int(escape, 16))))
            index += 3
        elif char == "*":
            tokens.append(".*")
            index += 1
        else:
            tokens.append(re.escape(char))
            index += 1
    regex = "".join(tokens) + ("$" if anchored else "")
    return re.match(f"^{regex}", _tdm_normalize_path(path)) is not None


def _tdm_reservation_value(raw: object) -> str | None:
    if type(raw) is int and raw in (0, 1):
        return str(raw)
    return None


def _tdm_file_value(tdm_text: str, path: str) -> str | None:
    try:
        document = json.loads(tdm_text)
    except json.JSONDecodeError:
        return None
    if not isinstance(document, list):
        return None
    for rule in document:
        if not isinstance(rule, dict):
            continue
        location = rule.get("location")
        if not isinstance(location, str) or not _tdm_pattern_matches(location, path):
            continue
        # The first matching rule is the most specific; a protocol-error value leaves it unset.
        return _tdm_reservation_value(rule.get("tdm-reservation"))
    return None


def _tdm_header_value(headers: Mapping[str, str]) -> str | None:
    raw = header_value(headers, "tdm-reservation")
    if raw is None:
        return None
    value = str(raw).strip()
    return value if value in {"0", "1"} else None


class _TdmMetaParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.values: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "meta":
            return
        attributes = {name.lower(): value for name, value in attrs if name}
        if (attributes.get("name") or "").lower() != "tdm-reservation":
            return
        self.values.append((attributes.get("content") or "").strip())


def _tdm_meta_value(html: str) -> str | None:
    parser = _TdmMetaParser()
    parser.feed(html)
    for value in parser.values:
        if value in {"0", "1"}:
            return value
    return None


def evaluate_tdm(
    tdm_text: str,
    url: str,
    *,
    headers: Mapping[str, str] | Sequence[Mapping[str, str]] | None = None,
    html: str | None = None,
    content_type: str | None = None,
    source_digest: str | None = None,
) -> TdmDecision:
    path = urlsplit(canonicalize_url(url)).path or "/"
    value = _tdm_file_value(tdm_text, path)
    source = "file" if value is not None else "none"
    if headers is not None:
        layers = (headers,) if isinstance(headers, Mapping) else tuple(headers)
        for layer in layers:
            header = _tdm_header_value(layer)
            if header is not None:
                value, source = header, "header"
    if html is not None and (content_type or "").split(";", 1)[0].strip().lower() == "text/html":
        meta = _tdm_meta_value(html)
        if meta is not None:
            value, source = meta, "meta"
    decided = value or "unspecified"
    respect = declarations.tdm()["respect_reservation"]
    return TdmDecision(
        allowed=not (respect and decided == "1"),
        value=decided,
        source=source,
        source_digest=source_digest or hashlib.sha256(tdm_text.encode("utf-8")).hexdigest(),
    )


def empty_tdm() -> TdmDecision:
    """The decision recorded when the policy does not respect a reservation."""
    return TdmDecision(True, "unspecified", "none", hashlib.sha256(b"").hexdigest())


def final_tdm_decision(client, request_url, target, source, timeout_seconds) -> TdmDecision:
    """Fold the origin file, every response hop and the HTML meta of the fetched page."""
    final_url = canonicalize_url(target.final_url)
    requested = urlsplit(canonicalize_url(request_url))
    final = urlsplit(final_url)
    if (final.scheme, final.netloc) != (requested.scheme, requested.netloc):
        source = client.fetch_tdm(final_url, timeout_seconds=min(15.0, timeout_seconds))
    return evaluate_tdm(
        source.text,
        final_url,
        headers=target.hop_headers or (target.headers,),
        html=target.body.decode("utf-8", errors="replace"),
        content_type=header_value(target.headers, "Content-Type"),
        source_digest=source.digest,
    )


def page_tdm_decision(client, page_url, timeout_seconds) -> TdmDecision:
    """Apply the origin file rule of one crawl page URL."""
    source = client.fetch_tdm(page_url, timeout_seconds=min(15.0, timeout_seconds))
    return evaluate_tdm(source.text, page_url, source_digest=source.digest)
