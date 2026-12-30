"""Policy-first, body-redacted admission primitives for web ingestion."""

from __future__ import annotations

import hashlib
import ipaddress
import math
import posixpath
import re
import socket
import time
import urllib.robotparser
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from . import declarations
from .contracts import IngestionError, IngestionRequest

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
    try:
        canonical_url = canonicalize_url(url)
    except ValueError:
        return TargetDecision(False, "", "invalid_url")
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


def target_decision(
    url: str, resolver: Callable[[str], Iterable[str]] | None = None
) -> TargetDecision:
    """Validate one target with the declared policy and the caller's resolver."""
    policy = TargetPolicy()
    if resolver is not None:
        return validate_target(url, policy=policy, resolver=resolver)
    return validate_target(url, policy=policy)


def validate_redirect_chain(
    urls: Iterable[str],
    *,
    policy: TargetPolicy,
    resolver: Callable[[str], Iterable[str]] = default_resolver,
) -> TargetDecision:
    sequence = list(urls)
    if not sequence:
        return TargetDecision(False, "", "empty_redirect_chain")
    latest = TargetDecision(False, "", "empty_redirect_chain")
    for target in sequence:
        latest = validate_target(target, policy=policy, resolver=resolver)
        if not latest.allowed:
            return latest
    return latest


def match_workload(request: IngestionRequest, workloads: dict[str, dict[str, Any]]) -> str | None:
    """Return the authorized workload id whose declared identity the request repeats exactly."""
    requested_url = canonicalize_url(request.url)
    for workload_id, entry in workloads.items():
        if canonicalize_url(str(entry["url"])) != requested_url:
            continue
        if str(entry["purpose"]).strip() != request.purpose.strip():
            continue
        if str(entry["mode"]) != request.mode or int(entry["max_pages"]) != request.max_pages:
            continue
        if request.timeout_seconds > float(entry["timeout_seconds"]):
            continue
        return workload_id
    return None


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


def _selected_robots_groups(
    robots_text: str, agent: str
) -> list[tuple[list[str], list[tuple[str, str]]]]:
    """Return the groups whose user-agent token equals the gate's product token, or `*`."""
    product = agent.split("/", 1)[0].lower()
    groups = _robots_groups(robots_text)
    specific = [
        group
        for group in groups
        if any(name and name != "*" and name.lower() == product for name in group[0])
    ]
    return specific or [group for group in groups if any(name == "*" for name in group[0])]


def _robots_rule_text(
    groups: list[tuple[list[str], list[tuple[str, str]]]], product: str
) -> list[str]:
    """Name every selected group for the product token so robotparser matches it exactly."""
    lines: list[str] = []
    for _agents, directives in groups:
        lines.append(f"User-agent: {product}")
        lines.extend(
            f"{name}: {value}" for name, value in directives if name in ("allow", "disallow")
        )
    return lines


def parse_content_signals(robots_text: str, *, user_agent: str | None = None) -> dict[str, str]:
    """Return the Content-Signal values of the group that applies to the gate's user agent."""
    agent = (user_agent or ingestion_agent()).lower()
    signals: dict[str, str] = {}
    for _agents, directives in _selected_robots_groups(robots_text, agent):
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


DECIMAL_SECONDS = re.compile(r"[0-9]+(?:\.[0-9]+)?")


def parse_crawl_delay(robots_text: str, *, user_agent: str | None = None) -> float | None:
    """Return the Crawl-delay of the group that applies to the gate's user agent."""
    agent = (user_agent or ingestion_agent()).lower()
    delay: float | None = None
    for _agents, directives in _selected_robots_groups(robots_text, agent):
        for name, value in directives:
            if name != "crawl-delay" or not DECIMAL_SECONDS.fullmatch(value):
                continue
            parsed = float(value)
            if math.isfinite(parsed):
                delay = parsed
    return delay


def evaluate_robots(
    robots_text: str,
    url: str,
    *,
    user_agent: str | None = None,
    source_digest: str | None = None,
) -> RobotsDecision:
    agent = user_agent or ingestion_agent()
    product = agent.split("/", 1)[0]
    parser = urllib.robotparser.RobotFileParser()
    parser.parse(_robots_rule_text(_selected_robots_groups(robots_text, agent), product.lower()))
    allowed = parser.can_fetch(product, url)
    delay = parse_crawl_delay(robots_text, user_agent=agent)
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
        delay,
        digest,
        signal_name,
        signal_value,
        signal_allowed,
    )


ADDRESS_REASONS = ("blocked_ip:", "unparseable_resolved_ip:")


def safe_reason(reason: str) -> str:
    """Strip any IP address from a target refusal so no refusal receipt holds a private target."""
    for marker in ADDRESS_REASONS:
        head, separator, _tail = reason.partition(marker)
        if separator:
            return f"{head}{marker.rstrip(':')}"
    return reason


def destination_robots(
    client,
    url: str,
    timeout_seconds: float,
    *,
    clock: Callable[[], float] = time.monotonic,
) -> tuple[RobotsDecision | None, str, str, float]:
    """Evaluate robots for a redirect destination before its request.

    Returns the decision, the refusal stage (empty when allowed), the refusal reason and the
    allowed crawl delay within the remaining budget.
    """
    started = clock()
    try:
        decision = client.fetch_robots(url, timeout_seconds=min(15.0, timeout_seconds))
    except IngestionError as exc:
        return None, "hop_robots", str(exc), 0.0
    remaining = timeout_seconds - (clock() - started)
    if not decision.allowed:
        return decision, "hop_robots", decision.reason, 0.0
    if not decision.content_signal_allowed:
        reason = f"content_signal_disallow:{decision.content_signal_name}"
        return decision, "hop_content_signal", reason, 0.0
    delay, delay_reason = crawl_delay_allowed(decision, remaining)
    if delay_reason:
        return decision, "hop_robots", delay_reason, 0.0
    return decision, "", "", delay


def crawl_delay_allowed(robots: RobotsDecision, timeout_seconds: float) -> tuple[float, str]:
    """Return the wait before the page request, or a refusal reason when it exceeds the budget."""
    delay = float(robots.crawl_delay_seconds or 0.0)
    if not declarations.respect_crawl_delay() or delay <= 0:
        return 0.0, ""
    if delay >= timeout_seconds:
        return delay, "crawl_delay_exceeds_timeout"
    return delay, ""


def is_allowed_content_type(content_type: str | None) -> bool:
    return (
        bool(content_type)
        and content_type.split(";", 1)[0].strip().lower() in allowed_content_types()
    )
