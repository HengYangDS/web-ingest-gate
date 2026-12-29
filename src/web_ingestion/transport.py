"""Bounded, redirect-aware public HTTP transport."""

from __future__ import annotations

import hashlib
import http.client
import ssl
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable
from urllib.parse import urljoin, urlsplit

import certifi

from .contracts import HttpFetch, IngestionError, RawHttpResponse, header_value
from .policy import RobotsDecision, TargetPolicy, evaluate_robots, ingestion_agent, validate_target
from .tdm import TdmSource

ROBOTS_MAX_BYTES = 512 * 1024


def _http_status_code(reason: str) -> int | None:
    prefix = "http_status:"
    if not reason.startswith(prefix):
        return None
    code = reason[len(prefix) :]
    return int(code) if code.isascii() and code.isdigit() else None


def default_transport(url: str, *, timeout_seconds: float, max_bytes: int) -> RawHttpResponse:
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
            return None

    request = urllib.request.Request(url, headers={"User-Agent": ingestion_agent()})
    # The locked roots decide TLS trust, so a host's own bundle neither admits nor refuses a target.
    locked_roots = ssl.create_default_context(cafile=certifi.where())
    opener = urllib.request.build_opener(
        NoRedirect, urllib.request.HTTPSHandler(context=locked_roots)
    )
    try:
        response = opener.open(request, timeout=timeout_seconds)  # noqa: S310 - admission validates target first
    except urllib.error.HTTPError as exc:
        response = exc
    with response:
        return RawHttpResponse(
            url=response.geturl(),
            status_code=response.status,
            headers={key: value for key, value in response.headers.items()},
            body=response.read(max_bytes + 1),
        )


class SafeHttpClient:
    """Fetch public HTTP(S) targets one hop at a time after policy admission."""

    def __init__(
        self,
        *,
        resolver: Callable[[str], Iterable[str]] | None = None,
        transport: Callable[..., RawHttpResponse] = default_transport,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.resolver = resolver
        self.transport = transport
        self.clock = clock

    def _admit(self, url: str) -> str:
        kwargs = {"policy": TargetPolicy()}
        if self.resolver is not None:
            kwargs["resolver"] = self.resolver
        decision = validate_target(url, **kwargs)
        if not decision.allowed:
            raise IngestionError(decision.reason)
        return decision.canonical_url

    def fetch(
        self,
        url: str,
        *,
        timeout_seconds: float,
        max_bytes: int,
        robot_check: Callable[[str, float], None] | None = None,
    ) -> HttpFetch:
        started = self.clock()
        current = self._admit(url)
        chain = [current]
        hop_headers: list[dict[str, str]] = []
        first = True
        for _ in range(6):
            remaining = timeout_seconds - (self.clock() - started)
            if remaining <= 0:
                raise IngestionError("request_timeout")
            if not first and robot_check is not None:
                robot_check(current, remaining)
                remaining = timeout_seconds - (self.clock() - started)
                if remaining <= 0:
                    raise IngestionError("request_timeout")
            first = False
            try:
                response = self.transport(current, timeout_seconds=remaining, max_bytes=max_bytes)
            except IngestionError:
                raise
            except (OSError, http.client.HTTPException) as exc:
                raise IngestionError(f"network_error:{type(exc).__name__}") from exc
            hop_headers.append(response.headers)
            if response.status_code >= 400:
                raise IngestionError(f"http_status:{response.status_code}")
            if len(response.body) > max_bytes:
                raise IngestionError("response_exceeds_byte_budget")
            if response.status_code in {301, 302, 303, 307, 308}:
                location = header_value(response.headers, "Location")
                if not location:
                    raise IngestionError("redirect_without_location")
                try:
                    joined = urljoin(current, location)
                except ValueError as exc:
                    raise IngestionError("invalid_url") from exc
                current = self._admit(joined)
                chain.append(current)
                continue
            return HttpFetch(
                chain[0],
                current,
                response.status_code,
                response.headers,
                response.body,
                tuple(chain),
                tuple(hop_headers),
            )
        raise IngestionError("redirect_limit_exceeded")

    def fetch_robots(self, url: str, *, timeout_seconds: float):
        try:
            parts = urlsplit(url)
        except ValueError as exc:
            raise IngestionError("robots_unavailable:invalid_url") from exc
        robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
        agent = ingestion_agent()
        try:
            response = self.fetch(
                robots_url, timeout_seconds=timeout_seconds, max_bytes=ROBOTS_MAX_BYTES
            )
        except IngestionError as exc:
            status = _http_status_code(str(exc))
            if status is not None and 400 <= status < 500:
                return evaluate_robots(
                    "",
                    url,
                    user_agent=agent,
                    source_digest=hashlib.sha256(b"").hexdigest(),
                )
            if status is not None and 500 <= status < 600:
                return RobotsDecision(
                    False,
                    f"robots_unreachable:http_status:{status}",
                    None,
                    hashlib.sha256(b"").hexdigest(),
                )
            raise IngestionError(f"robots_unavailable:{exc}") from exc
        return evaluate_robots(
            response.body.decode("utf-8", errors="replace"),
            url,
            user_agent=agent,
            source_digest=hashlib.sha256(response.body).hexdigest(),
        )

    def fetch_tdm(self, url: str, *, timeout_seconds: float) -> TdmSource:
        try:
            parts = urlsplit(url)
        except ValueError as exc:
            raise IngestionError("tdm_unavailable:invalid_url") from exc
        tdm_url = f"{parts.scheme}://{parts.netloc}/.well-known/tdmrep.json"
        try:
            response = self.fetch(tdm_url, timeout_seconds=timeout_seconds, max_bytes=256 * 1024)
        except IngestionError as exc:
            if str(exc) == "http_status:404":
                return TdmSource("", hashlib.sha256(b"").hexdigest())
            raise IngestionError(f"tdm_unavailable:{exc}") from exc
        return TdmSource(
            response.body.decode("utf-8", errors="replace"),
            hashlib.sha256(response.body).hexdigest(),
        )
