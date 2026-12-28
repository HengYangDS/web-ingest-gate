# Design

## Context

See [proposal.md](proposal.md). `preflight` evaluates robots.txt for `request.url` before the
fetch, then fetches the page (following redirects with each hop validated by
`SafeHttpClient._admit`). The TDM decision after the fetch already switches to the final
origin's file when the origin changed. Robots does not: a cross-origin redirect's target
origin's robots.txt is never read, so the final page is admitted on the first origin's robots
decision.

## Goals / Non-Goals

**Goals:**

- Deny a final page whose origin's robots.txt or `Content-Signal` refuses it when a redirect
  changes origin, and record the final origin's robots decision in the receipt.

**Non-Goals:**

- Re-evaluating robots for same-origin redirects (the origin is the same).
- Re-fetching robots for each redirect hop on the way; only the final origin is evaluated in
  addition to the requested origin.
- Changing crawl page-level robots.

## Decisions

1. **Second evaluation after the fetch when the origin changes.** `preflight` compares
   `(scheme, netloc)` of `canonicalize_url(request.url)` and `canonicalize_url(target.final_url)`.
   When they differ, it calls `fetch_robots(target.final_url)`, refuses a fetch error under
   `robots`, a disallowed result under `final_robots` with reason `robots_disallow`, and a
   refused signal under `final_content_signal` with `content_signal_disallow:<signal>`. The
   admitted `RobotsDecision` becomes the final one, so the staged receipt's `robots_decision`,
   `robots_reason`, `robots_sha256`, `content_signal` and `crawl_delay_seconds` describe the
   origin of the page that was kept.
2. **Refusal receipts for the final origin stay under the same stage names as crawl pages.**
   Crawl pages already use `page_robots` and `page_content_signal` for their own origin;
   `final_robots` and `final_content_signal` name the final URL of a preflight redirect.
3. **Two helpers move to `policy.py` to keep `controller.py` under the 500 effective-line
   ceiling.** `final_origin_robots` sits beside `evaluate_robots` and `validate_target`, and
   `_safe_reason` becomes `policy.safe_reason` beside the IP-reason code it strips. The TDM
   helper compares origins itself and is unchanged.

## Risks / Trade-offs

- [A same-origin redirect does not re-fetch robots] → the origin and path's robots rules are
  the same file; the first evaluation already covers that origin.
- [The final robots fetch failure refuses under `robots` rather than `final_robots`] → a fetch
  failure is not a decision of the final origin; `robots_unavailable:...` carries the cause.

## Migration

No stored receipts are rewritten. Receipts staged before this change with a cross-origin
redirect recorded the requested origin's robots; under the new policy the final origin's
robots governs.
