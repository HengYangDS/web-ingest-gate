"""Loopback-only Firecrawl protocol adapter."""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from typing import Any
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from ..contracts import AdapterError, ExtractedPage


class FirecrawlClient:
    """Talk only to an explicitly supplied local Firecrawl API endpoint."""

    def __init__(
        self,
        endpoint: str,
        *,
        timeout_seconds: float = 45.0,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        parsed = urlsplit(endpoint)
        if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "::1", "localhost"}:
            raise ValueError("Firecrawl endpoint must be loopback HTTP")
        self.endpoint = endpoint.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.clock = clock
        self.sleep = sleep

    def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        *,
        timeout_seconds: float | None = None,
    ) -> dict[str, Any]:
        encoded = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = Request(
            f"{self.endpoint}{path}",
            data=encoded,
            method=method,
            headers={"Content-Type": "application/json"} if encoded else {},
        )
        with urlopen(
            request, timeout=self.timeout_seconds if timeout_seconds is None else timeout_seconds
        ) as response:  # noqa: S310 - loopback validated
            data = json.loads(response.read().decode("utf-8"))
        if not isinstance(data, dict) or data.get("success") is False:
            raise AdapterError(f"Firecrawl API {method} {path} returned unsuccessful payload")
        return data

    @staticmethod
    def _page_from_result(page: dict[str, Any]) -> ExtractedPage:
        metadata = page.get("metadata") if isinstance(page.get("metadata"), dict) else {}
        content = page.get("markdown") or page.get("content") or ""
        title = metadata.get("title") if isinstance(metadata.get("title"), str) else None
        final_url = metadata.get("sourceURL") or metadata.get("url") or page.get("url")
        if not isinstance(final_url, str) or not final_url:
            raise AdapterError("Firecrawl response omitted source URL")
        return ExtractedPage(str(content), title, final_url)

    def scrape(self, url: str) -> list[ExtractedPage]:
        response = self._request("POST", "/v1/scrape", {"url": url, "formats": ["markdown"]})
        page = response.get("data")
        if not isinstance(page, dict):
            raise AdapterError("Firecrawl scrape response omitted page data")
        return [self._page_from_result(page)]

    def crawl(
        self,
        url: str,
        *,
        max_pages: int,
        delay: float | None = None,
        poll_interval_seconds: float = 0.1,
    ) -> list[ExtractedPage]:
        payload: dict[str, Any] = {
            "url": url,
            "limit": max_pages,
            "maxConcurrency": 1,
            "maxDiscoveryDepth": 1,
            "allowBackwardLinks": False,
            "ignoreSitemap": True,
            "scrapeOptions": {
                "formats": ["markdown"],
                "onlyMainContent": True,
                "timeout": 10_000,
            },
        }
        if delay is not None:
            payload["delay"] = delay
        deadline = self.clock() + self.timeout_seconds
        crawl_id: str | None = None
        try:
            created = self._request(
                "POST",
                "/v1/crawl",
                payload,
                timeout_seconds=max(0.001, deadline - self.clock()),
            )
            crawl_id = created.get("id")
            if not isinstance(crawl_id, str) or not crawl_id:
                raise AdapterError("Firecrawl crawl response omitted job identifier")
            while self.clock() < deadline:
                status = self._request(
                    "GET",
                    f"/v1/crawl/{crawl_id}",
                    timeout_seconds=max(0.001, deadline - self.clock()),
                )
                if status.get("status") == "completed":
                    data = status.get("data")
                    pages = (
                        [item for item in data if isinstance(item, dict)][:max_pages]
                        if isinstance(data, list)
                        else []
                    )
                    if not pages:
                        raise AdapterError("Firecrawl completed crawl without valid pages")
                    return [self._page_from_result(page) for page in pages]
                if status.get("status") in {"failed", "cancelled"}:
                    raise AdapterError(f"Firecrawl crawl ended with status {status.get('status')}")
                self.sleep(min(poll_interval_seconds, max(0.0, deadline - self.clock())))
        except (TimeoutError, OSError) as error:
            if crawl_id:
                self._best_effort_cancel(crawl_id)
            raise TimeoutError(
                f"Firecrawl crawl {crawl_id or 'unknown'} exceeded {self.timeout_seconds} seconds"
            ) from error
        if crawl_id:
            self._best_effort_cancel(crawl_id)
        raise TimeoutError(
            f"Firecrawl crawl {crawl_id or 'unknown'} exceeded {self.timeout_seconds} seconds"
        )

    def _best_effort_cancel(self, crawl_id: str) -> None:
        try:
            self._request(
                "DELETE", f"/v1/crawl/{crawl_id}", timeout_seconds=min(5.0, self.timeout_seconds)
            )
        except OSError, RuntimeError, ValueError:
            return

    def cancel(self, crawl_id: str) -> None:
        self._request("DELETE", f"/v1/crawl/{crawl_id}")
