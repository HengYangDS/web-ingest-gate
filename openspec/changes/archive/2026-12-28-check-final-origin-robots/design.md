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

1. **Second evaluation after the fetch when the final URL changed.** `preflight` compares
   `canonicalize_url(request.url)` with `canonicalize_url(target.final_url)`. When they differ,
   before the media-type check, it calls `fetch_robots(target.final_url)`, refuses a fetch error
   or a disallowed result under `final_robots` and a refused signal under
   `final_content_signal` with `content_signal_disallow:<signal>`, with the final URL recorded as
   `page_url`. The admitted `RobotsDecision` becomes the final one, so the staged receipt's
   `robots_decision`, `robots_reason`, `robots_sha256`, `content_signal` and
   `crawl_delay_seconds` describe the final URL.
2. **Refusal receipts use `final_robots` and `final_content_signal` with `page_url`.** Crawl
   pages already use `page_robots` and `page_content_signal` for their own URL; the final stages
   name the final URL of the preflight request.
3. **Three helpers move to keep `controller.py` under the 500 effective-line ceiling.**
   `final_robots` sits in `policy.py` beside `evaluate_robots` and `validate_target`,
   `_safe_reason` becomes `policy.safe_reason`, and the duplicate-content scan becomes
   `StageStore.has_duplicate`. The TDM helper is unchanged.

## Risks / Trade-offs

- [A redirect to another path on the same origin evaluates the path the first evaluation did
  not] → robots.txt is read again for the final URL (the same origin for a path change, the
  other origin's file for a cross-origin or scheme change).
- [The final robots fetch failure refuses under `final_robots`] → the stage names the final URL
  the decision belongs to; the reason is the same `robots_unavailable:...` the first robots
  fetch uses.

## Migration

No stored receipts are rewritten. Receipts staged before this change with a cross-origin
redirect recorded the requested origin's robots; under the new policy the final origin's
robots governs.
