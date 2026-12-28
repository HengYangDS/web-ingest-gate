"""Request lifecycle, admission decisions and adapter routing for Web Ingest Gate."""

from __future__ import annotations

import hashlib
import json
import secrets
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from . import declarations
from .adapters.static import extract as default_static_extractor
from .contracts import (
    MAX_RESPONSE_BYTES,
    ExtractedPage,
    HttpFetch,
    IngestionError,
    IngestionOutcome,
    IngestionRequest,
    header_value,
)
from .policy import (
    RobotsDecision,
    TargetPolicy,
    canonicalize_url,
    is_allowed_content_type,
    validate_target,
)
from .staging import StageStore, utc_now
from .tdm import TdmDecision, empty_tdm, final_tdm_decision, page_tdm_decision
from .transport import SafeHttpClient

Resolved = Callable[[str], Iterable[str]]
Admitted = tuple[HttpFetch, RobotsDecision, TdmDecision, str]
ADDRESS_REASONS = ("blocked_ip:", "unparseable_resolved_ip:")


def _safe_reason(reason: str) -> str:
    """Strip any IP address from a target refusal so no refusal receipt holds a private target."""
    for marker in ADDRESS_REASONS:
        head, separator, _tail = reason.partition(marker)
        if separator:
            return f"{head}{marker.rstrip(':')}"
    return reason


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


class IngestionController:
    """Admit a request against the reviewed declarations, then stage redacted receipts."""

    def __init__(
        self,
        *,
        http_client: SafeHttpClient | object | None = None,
        static_extractor: Callable[[bytes], str] = default_static_extractor,
        browser_handler: Callable[[IngestionRequest], list[ExtractedPage]] | None = None,
        workloads: dict[str, dict[str, Any]] | None = None,
        resolver: Resolved | None = None,
    ) -> None:
        self.http_client = http_client or SafeHttpClient()
        self.static_extractor = static_extractor
        self.browser_handler = browser_handler
        self.workloads = workloads if workloads is not None else declarations.authorized_workloads()
        self.resolver = resolver

    def _validate_target(self, url: str):
        policy = TargetPolicy()
        if self.resolver is not None:
            return validate_target(url, policy=policy, resolver=self.resolver)
        return validate_target(url, policy=policy)

    @staticmethod
    def _request_id() -> str:
        return secrets.token_hex(12)

    @staticmethod
    def _has_duplicate(stage_root: Path, digest: str) -> bool:
        for path in (
            (stage_root / "staging").glob("*.json") if (stage_root / "staging").exists() else ()
        ):
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
            except OSError, json.JSONDecodeError:
                continue
            if record.get("content_sha256") == digest:
                return True
        return False

    def _record_refusal(
        self,
        stage_root: Path | None,
        request: IngestionRequest,
        stage: str,
        reason: str,
        *,
        workload_id: str | None = None,
        public_target: bool = False,
        page_url: str | None = None,
        public_page: bool = False,
    ) -> None:
        if stage_root is None:
            return
        reason = _safe_reason(reason)
        options: dict[str, Any] = {}
        if public_target:
            options["requested_url"] = request.url
        if page_url is not None:
            options["page_url_sha256"] = hashlib.sha256(page_url.encode("utf-8")).hexdigest()
            if public_page:
                options["page_url"] = page_url
        StageStore(stage_root).record_refusal(
            stage=stage,
            reason=reason,
            requested_url_sha256=hashlib.sha256(request.url.encode("utf-8")).hexdigest(),
            purpose=request.purpose,
            mode=request.mode,
            workload_id=workload_id,
            **options,
        )

    def _refuse(
        self,
        stage_root: Path | None,
        request: IngestionRequest,
        stage: str,
        reason: str,
        *,
        workload_id: str | None = None,
        public_target: bool = False,
        page_url: str | None = None,
        public_page: bool = False,
    ) -> None:
        self._record_refusal(
            stage_root,
            request,
            stage,
            reason,
            workload_id=workload_id,
            public_target=public_target,
            page_url=page_url,
            public_page=public_page,
        )
        raise IngestionError(reason)

    def _stage_page(
        self,
        *,
        request: IngestionRequest,
        request_id: str,
        stage_root: Path,
        route: str,
        content: str,
        title: str | None,
        requested_url: str,
        final_url: str,
        redirect_chain: tuple[str, ...],
        robots: RobotsDecision,
        tdm: TdmDecision,
        content_type: str,
        workload_id: str,
        discovered_count: int,
        page_index: int,
        parser_version: str,
        raw_body_sha256: str | None = None,
    ) -> Path:
        digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
        duplicate = self._has_duplicate(stage_root, digest)
        record: dict[str, Any] = {
            "candidate": route,
            "request_id": request_id,
            "workload_id": workload_id,
            "purpose": request.purpose.strip(),
            "route": route,
            "requested_url": requested_url,
            "final_url": final_url,
            "source_url": final_url,
            "content_sha256": digest,
            "status": "duplicate" if duplicate else "success",
            "content_type": content_type,
            "fetched_at": utc_now(),
            "parser_version": parser_version,
            "robots_decision": "allowed" if robots.allowed else "disallowed",
            "robots_reason": robots.reason,
            "robots_sha256": robots.source_digest or hashlib.sha256(b"").hexdigest(),
            "crawl_delay_seconds": float(robots.crawl_delay_seconds or 0.0),
            "content_signal": {
                "signal": robots.content_signal_name,
                "value": robots.content_signal_value,
                "decision": "allowed" if robots.content_signal_allowed else "refused",
            },
            "tdm_sha256": tdm.source_digest or hashlib.sha256(b"").hexdigest(),
            "tdm_reservation": {
                "value": tdm.value,
                "source": tdm.source,
                "decision": "allowed" if tdm.allowed else "refused",
            },
            "policy_decision": "admitted",
            "policy_reason": f"authorized_workload:{workload_id}",
            "policy_version": declarations.policy_version(),
            "redirect_chain": list(redirect_chain),
            "dedupe_decision": "duplicate" if duplicate else "unique",
            "budget": {"max_pages": request.max_pages, "timeout_seconds": request.timeout_seconds},
            "page_index": page_index,
            "pages_discovered": discovered_count,
            "quality": {
                "characters": len(content),
                "title_present": bool(title),
                "discovered_count": discovered_count,
            },
        }
        if raw_body_sha256 is not None:
            record["raw_body_sha256"] = raw_body_sha256
        return StageStore(stage_root).stage(record)

    def preflight(self, request: IngestionRequest, *, stage_root: Path | None = None) -> Admitted:
        decision = self._validate_target(request.url)
        if not decision.allowed:
            self._refuse(stage_root, request, "target", decision.reason)
        workload_id = match_workload(request, self.workloads)
        if workload_id is None:
            self._refuse(
                stage_root, request, "allowlist", "workload_not_authorized", public_target=True
            )
        assert workload_id is not None
        try:
            robots = self.http_client.fetch_robots(
                request.url, timeout_seconds=min(15.0, request.timeout_seconds)
            )
        except IngestionError as exc:
            self._refuse(
                stage_root, request, "robots", str(exc), workload_id=workload_id, public_target=True
            )
        if not robots.allowed:
            self._refuse(
                stage_root,
                request,
                "robots",
                robots.reason,
                workload_id=workload_id,
                public_target=True,
            )
        if not robots.content_signal_allowed:
            self._refuse(
                stage_root,
                request,
                "content_signal",
                f"content_signal_disallow:{robots.content_signal_name}",
                workload_id=workload_id,
                public_target=True,
            )
        respect_tdm = declarations.tdm()["respect_reservation"]
        tdm = empty_tdm()
        if respect_tdm:
            try:
                tdm_source = self.http_client.fetch_tdm(
                    request.url, timeout_seconds=min(15.0, request.timeout_seconds)
                )
            except IngestionError as exc:
                self._refuse(
                    stage_root,
                    request,
                    "tdm",
                    str(exc),
                    workload_id=workload_id,
                    public_target=True,
                )
        try:
            target = self.http_client.fetch(
                request.url, timeout_seconds=request.timeout_seconds, max_bytes=MAX_RESPONSE_BYTES
            )
        except IngestionError as exc:
            self._refuse(
                stage_root,
                request,
                "transport",
                str(exc),
                workload_id=workload_id,
                public_target=True,
            )
        if not is_allowed_content_type(header_value(target.headers, "Content-Type")):
            self._refuse(
                stage_root,
                request,
                "content_type",
                "content_type_not_allowed",
                workload_id=workload_id,
                public_target=True,
            )
        if respect_tdm:
            try:
                tdm = final_tdm_decision(
                    self.http_client, request.url, target, tdm_source, request.timeout_seconds
                )
            except IngestionError as exc:
                self._refuse(
                    stage_root,
                    request,
                    "tdm",
                    str(exc),
                    workload_id=workload_id,
                    public_target=True,
                )
            if not tdm.allowed:
                self._refuse(
                    stage_root,
                    request,
                    "tdm",
                    f"tdm_reserved:{tdm.source}",
                    workload_id=workload_id,
                    public_target=True,
                )
        return target, robots, tdm, workload_id

    def ingest(
        self,
        request: IngestionRequest,
        *,
        stage_root: Path,
        admitted: Admitted | None = None,
    ) -> IngestionOutcome:
        target, robots, tdm, workload_id = (
            admitted if admitted is not None else self.preflight(request, stage_root=stage_root)
        )
        routes = declarations.mode_routes()
        route = routes.get(request.mode)
        if route is None:
            raise IngestionError(f"mode_not_routed:{request.mode}")
        request_id = self._request_id()
        if route == routes.get("static"):
            try:
                content = self.static_extractor(target.body)
            except IngestionError as exc:
                self._refuse(
                    stage_root,
                    request,
                    "extraction",
                    str(exc),
                    workload_id=workload_id,
                    public_target=True,
                )
            receipt = self._stage_page(
                request=request,
                request_id=request_id,
                stage_root=stage_root,
                route=route,
                content=content,
                title=None,
                requested_url=target.requested_url,
                final_url=target.final_url,
                redirect_chain=target.redirect_chain,
                robots=robots,
                tdm=tdm,
                content_type=header_value(target.headers, "Content-Type") or "",
                workload_id=workload_id,
                discovered_count=1,
                page_index=0,
                parser_version=_trafilatura_version(),
                raw_body_sha256=hashlib.sha256(target.body).hexdigest(),
            )
            return IngestionOutcome(request_id, route, (receipt,), content)
        if self.browser_handler is None:
            self._refuse(
                stage_root,
                request,
                "handler",
                "browser_route_requires_controlled_firecrawl_handler",
                workload_id=workload_id,
                public_target=True,
            )
        assert self.browser_handler is not None
        pages = self.browser_handler(request)
        if not isinstance(pages, list) or not 1 <= len(pages) <= request.max_pages:
            self._refuse(
                stage_root,
                request,
                "budget",
                "discovered_count_exceeds_page_budget",
                workload_id=workload_id,
                public_target=True,
            )
        receipts: list[Path] = []
        contents: list[str] = []
        for index, page in enumerate(pages):
            decision = self._validate_target(page.final_url)
            if not decision.allowed:
                self._record_refusal(
                    stage_root,
                    request,
                    "page_target",
                    f"firecrawl_result_target:{decision.reason}",
                    workload_id=workload_id,
                    public_target=True,
                    page_url=page.final_url,
                )
                continue
            try:
                page_robots = self.http_client.fetch_robots(
                    decision.canonical_url, timeout_seconds=min(15.0, request.timeout_seconds)
                )
            except IngestionError as exc:
                self._record_refusal(
                    stage_root,
                    request,
                    "page_robots",
                    str(exc),
                    workload_id=workload_id,
                    public_target=True,
                    page_url=page.final_url,
                    public_page=True,
                )
                continue
            if not page_robots.allowed:
                self._record_refusal(
                    stage_root,
                    request,
                    "page_robots",
                    page_robots.reason,
                    workload_id=workload_id,
                    public_target=True,
                    page_url=page.final_url,
                    public_page=True,
                )
                continue
            if not page_robots.content_signal_allowed:
                self._record_refusal(
                    stage_root,
                    request,
                    "page_content_signal",
                    f"content_signal_disallow:{page_robots.content_signal_name}",
                    workload_id=workload_id,
                    public_target=True,
                    page_url=page.final_url,
                    public_page=True,
                )
                continue
            if not declarations.tdm()[
                "respect_reservation"
            ] or decision.canonical_url == canonicalize_url(target.final_url):
                page_tdm = tdm
            else:
                try:
                    page_tdm = page_tdm_decision(
                        self.http_client, decision.canonical_url, request.timeout_seconds
                    )
                except IngestionError as exc:
                    self._record_refusal(
                        stage_root,
                        request,
                        "page_tdm",
                        str(exc),
                        workload_id=workload_id,
                        public_target=True,
                        page_url=page.final_url,
                        public_page=True,
                    )
                    continue
            if not page_tdm.allowed:
                self._record_refusal(
                    stage_root,
                    request,
                    "page_tdm",
                    f"tdm_reserved:{page_tdm.source}",
                    workload_id=workload_id,
                    public_target=True,
                    page_url=page.final_url,
                    public_page=True,
                )
                continue
            receipts.append(
                self._stage_page(
                    request=request,
                    request_id=request_id,
                    stage_root=stage_root,
                    route=route,
                    content=page.content,
                    title=page.title,
                    requested_url=request.url,
                    final_url=decision.canonical_url,
                    redirect_chain=target.redirect_chain,
                    robots=page_robots,
                    tdm=page_tdm,
                    content_type="text/markdown",
                    workload_id=workload_id,
                    discovered_count=len(pages),
                    page_index=index,
                    parser_version=f"{route}@v1",
                )
            )
            contents.append(page.content)
        if not receipts:
            self._refuse(
                stage_root,
                request,
                "page",
                "no_page_admitted",
                workload_id=workload_id,
                public_target=True,
            )
        return IngestionOutcome(request_id, route, tuple(receipts), "\n".join(contents))


def _trafilatura_version() -> str:
    from importlib.metadata import PackageNotFoundError, version

    try:
        return f"trafilatura@{version('trafilatura')}"
    except PackageNotFoundError:
        return "trafilatura@unknown"
