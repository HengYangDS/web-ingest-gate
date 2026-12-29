# Design

## Context

See [proposal.md](proposal.md). `SafeHttpClient.fetch_robots` calls `self.fetch` for
`<scheme>://<netloc>/robots.txt` with `max_bytes=256 * 1024`. `fetch` raises
`IngestionError("http_status:<code>")` for every status of 400 or more; `fetch_robots` maps only
`http_status:404` to an empty robots evaluation and wraps every other error as
`robots_unavailable:<exc>`. RFC 9309 §2.3.1.3 says a 4xx response makes robots.txt unavailable
and the crawler may access the server's resources; §2.3.1.4 says a 5xx response or a network
failure makes it unreachable and the crawler must assume complete disallow; §2.5 requires a
parsing limit of at least 500 KiB.

## Goals / Non-Goals

**Goals:**

- Follow RFC 9309 access results for 4xx and 5xx robots.txt responses and meet the 500 KiB
  parsing limit.
- Keep every refusal an `IngestionError` with a refusal receipt under the existing stage names.

**Non-Goals:**

- Treating network errors, timeouts, invalid URLs, redirect limits, byte-budget overflow or a
  blocked address as a disallow decision; those keep the existing `robots_unavailable:...`
  refusal (the gate still fails closed on them).
- Changing `tdmrep.json` status handling.
- Caching robots.txt or obeying `Crawl-delay`.

## Decisions

1. **Status classification lives in `fetch_robots`.** Catching `IngestionError` from the
   robots fetch, the reason `http_status:<code>` is parsed into an integer. A code in 400–499
   returns `evaluate_robots("", url, ...)` with the empty-file digest (same as 404); a code in
   500–599 returns `RobotsDecision(allowed=False, reason="robots_unreachable:http_status:<code>",
crawl_delay_seconds=None, source_digest=<empty-file digest>)`. Any other error keeps
   `raise IngestionError(f"robots_unavailable:{exc}")`. `SafeHttpClient.fetch` raises
   `http_status:<code>` before the byte-budget check, so a 4xx or 5xx response with a large error
   body still follows the status semantics.
2. **The unreachable reason names RFC 9309's category and the status.** The refusal stage stays
   `robots`, `final_robots` or `page_robots` (whichever fetched the file), so existing stage
   semantics and schemas hold; the reason tells an unreachable file from a disallow rule.
3. **Robots byte budget 512 KiB.** `fetch_robots` passes `max_bytes=512 * 1024`; a larger file
   still fails closed with `robots_unavailable:response_exceeds_byte_budget`.

## Risks / Trade-offs

- [A 403 robots.txt now allows access where it previously refused] → RFC 9309 §2.3.1.3 defines
  4xx as unavailable; a site that wants to disallow must serve a robots.txt or a 5xx.
- [A 5xx is refused as a robots decision instead of `robots_unavailable`] → admission outcome
  is unchanged (both refuse); the receipt reason now states the RFC 9309 complete-disallow
  result.

## Migration

No stored receipts are rewritten. Refusal receipts written before this change for a 5xx
robots.txt carry `robots_unavailable:http_status:<code>`; new ones carry
`robots_unreachable:http_status:<code>`.
