"""Policy-first, body-redacted admission primitives for web ingestion."""

from __future__ import annotations

import hashlib
import ipaddress
import json
import posixpath
import re
import socket
import urllib.robotparser
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from . import declarations

TRACKING_PARAMETERS = frozenset({"fbclid", "gclid", "mc_cid", "mc_eid"})
FORBIDDEN_PERSISTENCE_FIELDS = frozenset({"body", "content", "html", "markdown", "raw_response"})
STAGE_REQUIRED_FIELDS = frozenset(
    {
        "candidate",
        "requested_url",
        "final_url",
        "source_url",
        "content_sha256",
        "status",
        "content_type",
        "fetched_at",
        "parser_version",
        "robots_decision",
        "content_signal",
        "tdm_reservation",
        "policy_decision",
    }
)
STAGE_OPERATIONAL_FIELDS = frozenset(
    {
        "request_id",
        "purpose",
        "route",
        "redirect_chain",
        "dedupe_decision",
        "budget",
        "quality",
    }
)


def ingestion_agent() -> str:
    return declarations.user_agent()


def allowed_content_types() -> frozenset[str]:
    return declarations.allowed_media_types()


@dataclass(frozen=True)
class TargetPolicy:
    allowed_schemes: frozenset[str] = field(default_factory=declarations.allowed_schemes)


@dataclass(frozen=True)
class TargetDecision:
    allowed: bool
    canonical_url: str
    reason: str


@dataclass(frozen=True)
class RobotsDecision:
    allowed: bool
    reason: str
    crawl_delay_seconds: float | None
    source_digest: str = ""
    content_signal_name: str = field(
        default_factory=lambda: declarations.content_signal()["signal"]
    )
    content_signal_value: str = "unspecified"
    content_signal_allowed: bool = True


class PromotionError(ValueError):
    """A receipt may not cross the staging-to-promotion boundary."""


def canonicalize_url(url: str) -> str:
    """Canonicalize HTTP URL identity without changing semantic query values."""
    parts = urlsplit(url)
    scheme = parts.scheme.lower()
    hostname = (parts.hostname or "").lower()
    port = parts.port
    if (
        hostname
        and port
        and not ((scheme == "https" and port == 443) or (scheme == "http" and port == 80))
    ):
        netloc = f"{hostname}:{port}"
    else:
        netloc = hostname
    normalized_path = posixpath.normpath(parts.path or "/")
    if not normalized_path.startswith("/"):
        normalized_path = f"/{normalized_path}"
    if parts.path.endswith("/") and normalized_path != "/":
        normalized_path += "/"
    query_items = [
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if not key.lower().startswith("utm_") and key.lower() not in TRACKING_PARAMETERS
    ]
    return urlunsplit(
        (scheme, netloc, normalized_path, urlencode(sorted(query_items), doseq=True), "")
    )


def default_resolver(hostname: str) -> list[str]:
    return sorted(
        {record[4][0] for record in socket.getaddrinfo(hostname, None, type=socket.SOCK_STREAM)}
    )


def _blocked_ip_reason(address: str) -> str | None:
    try:
        value = ipaddress.ip_address(address)
    except ValueError:
        return f"unparseable_resolved_ip:{address}"
    if not value.is_global:
        return f"blocked_ip:{value.compressed}"
    return None


def validate_target(
    url: str, *, policy: TargetPolicy, resolver: Callable[[str], Iterable[str]] = default_resolver
) -> TargetDecision:
    """Reject non-web, credentialed, unresolvable, and non-public targets."""
    canonical_url = canonicalize_url(url)
    parts = urlsplit(canonical_url)
    if parts.scheme not in policy.allowed_schemes:
        return TargetDecision(False, canonical_url, f"blocked_scheme:{parts.scheme or 'missing'}")
    if not parts.hostname:
        return TargetDecision(False, canonical_url, "missing_hostname")
    original = urlsplit(url)
    if original.username or original.password:
        return TargetDecision(False, canonical_url, "embedded_credentials")
    try:
        direct_ip = ipaddress.ip_address(parts.hostname)
    except ValueError:
        try:
            addresses = list(resolver(parts.hostname))
        except OSError as exc:
            return TargetDecision(False, canonical_url, f"dns_error:{type(exc).__name__}")
        if not addresses:
            return TargetDecision(False, canonical_url, "dns_no_addresses")
    else:
        addresses = [str(direct_ip)]
    for address in addresses:
        if reason := _blocked_ip_reason(address):
            return TargetDecision(False, canonical_url, reason)
    return TargetDecision(True, canonical_url, "public_http_target")


def validate_redirect_chain(
    urls: Iterable[str],
    *,
    policy: TargetPolicy,
    resolver: Callable[[str], Iterable[str]] = default_resolver,
) -> TargetDecision:
    sequence = list(urls)
    if not sequence:
        return TargetDecision(False, "", "empty_redirect_chain")
    latest = TargetDecision(False, canonicalize_url(sequence[0]), "empty_redirect_chain")
    for target in sequence:
        latest = validate_target(target, policy=policy, resolver=resolver)
        if not latest.allowed:
            return latest
    return latest


CONTENT_SIGNAL_NAMES = declarations.CONTENT_SIGNAL_NAMES
CONTENT_SIGNAL_VALUES = frozenset({"yes", "no"})


def _robots_groups(robots_text: str) -> list[tuple[list[str], list[tuple[str, str]]]]:
    groups: list[tuple[list[str], list[tuple[str, str]]]] = []
    agents: list[str] = []
    directives: list[tuple[str, str]] = []
    in_group = False
    for raw in robots_text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        name, _, value = line.partition(":")
        name = name.strip().lower()
        value = value.strip()
        if name == "user-agent":
            if in_group and directives:
                groups.append((agents, directives))
                agents, directives = [], []
            agents.append(value)
            in_group = True
        elif in_group:
            directives.append((name, value))
    if in_group:
        groups.append((agents, directives))
    return groups


def parse_content_signals(robots_text: str, *, user_agent: str | None = None) -> dict[str, str]:
    """Return the Content-Signal values of the group that applies to the gate's user agent."""
    agent = (user_agent or ingestion_agent()).lower()
    groups = _robots_groups(robots_text)
    specific = [
        group
        for group in groups
        if any(name and name != "*" and name.lower() in agent for name in group[0])
    ]
    selected = specific or [group for group in groups if any(name == "*" for name in group[0])]
    signals: dict[str, str] = {}
    for _agents, directives in selected:
        for name, value in directives:
            if name != "content-signal":
                continue
            for pair in value.split(","):
                key, separator, raw_value = pair.partition("=")
                key = key.strip().lower()
                raw_value = raw_value.strip().lower()
                if separator and key in CONTENT_SIGNAL_NAMES and raw_value in CONTENT_SIGNAL_VALUES:
                    signals[key] = raw_value
    return signals


def evaluate_robots(
    robots_text: str,
    url: str,
    *,
    user_agent: str | None = None,
    source_digest: str | None = None,
) -> RobotsDecision:
    agent = user_agent or ingestion_agent()
    parser = urllib.robotparser.RobotFileParser()
    parser.parse(robots_text.splitlines())
    allowed = parser.can_fetch(agent, url)
    delay = parser.crawl_delay(agent)
    digest = source_digest or hashlib.sha256(robots_text.encode("utf-8")).hexdigest()
    signal_policy = declarations.content_signal()
    signal_name = signal_policy["signal"]
    signal_value = parse_content_signals(robots_text, user_agent=agent).get(
        signal_name, "unspecified"
    )
    signal_allowed = not (signal_policy["respect_no"] and signal_value == "no")
    return RobotsDecision(
        allowed,
        "robots_allowed" if allowed else "robots_disallow",
        float(delay) if delay is not None else None,
        digest,
        signal_name,
        signal_value,
        signal_allowed,
    )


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


def _tdm_pattern_matches(pattern: str, path: str) -> bool:
    anchored = pattern.endswith("$")
    body = pattern[:-1] if anchored else pattern
    regex = "".join(".*" if char == "*" else re.escape(char) for char in body)
    return re.match(f"^{regex}{'$' if anchored else ''}", path) is not None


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
    for key, raw in headers.items():
        if key.lower() == "tdm-reservation":
            value = str(raw).strip()
            return value if value in {"0", "1"} else None
    return None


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
    headers: Mapping[str, str] | None = None,
    html: str | None = None,
    content_type: str | None = None,
    source_digest: str | None = None,
) -> TdmDecision:
    path = urlsplit(url).path or "/"
    value = _tdm_file_value(tdm_text, path)
    source = "file" if value is not None else "none"
    if headers is not None:
        header = _tdm_header_value(headers)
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


def is_allowed_content_type(content_type: str | None) -> bool:
    return (
        bool(content_type)
        and content_type.split(";", 1)[0].strip().lower() in allowed_content_types()
    )
