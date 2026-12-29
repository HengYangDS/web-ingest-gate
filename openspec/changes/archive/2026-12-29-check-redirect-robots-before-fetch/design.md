# Design

## Context

See [proposal.md](proposal.md). `SafeHttpClient.fetch` follows up to five redirects; each hop
target passes `_admit` (public-target validation) but no robots check. `preflight` calls
`policy.final_robots` after the fetch returns, fetches robots.txt for the final URL and refuses
under `final_robots` or `final_content_signal`; by then the final page body has been read and
intermediate redirect destinations were never checked.

## Goals / Non-Goals

**Goals:**

- Evaluate robots and `Content-Signal` for each redirect destination before the destination
  request, and record the refusal before any body of that destination is fetched.
- Keep the admitted receipt's robots fields describing the destination that was actually
  admitted, with no duplicate robots fetch for an unchanged URL.

**Non-Goals:**

- Checking robots for the Firecrawl adapter's own page fetches; the adapter fetches pages
  outside the gate's HTTP client.
- Changing the requested URL's pre-fetch robots check or the crawl page-level robots check.
- Changing `Crawl-delay` handling for redirect destinations.

## Decisions

1. **A `robot_check` callback on `SafeHttpClient.fetch`.** `fetch(url, *, timeout_seconds,
max_bytes, robot_check=None)` computes the remaining request budget first and calls
   `robot_check(current, remaining)` before the transport request for every redirect destination
   (not for the initial URL, which `preflight` already checked). If the callback raises or the
   budget is exhausted, the fetch stops before that destination is requested.
2. **`preflight` supplies a cached checker and aborts with a distinct exception.** The checker
   keys evaluated destinations by `canonicalize_url` and evaluates robots on that canonical URL;
   the requested URL's decision, also evaluated on its canonical URL, seeds the cache. For a new
   destination it calls `policy.destination_robots` within the remaining request budget (fetch
   robots, refuse a fetch error or disallowed result under `hop_robots`, a refused signal under
   `hop_content_signal`, with the destination as `page_url`), writes the refusal receipt, and
   raises `contracts.HopRobotsRefusal` (a subclass of `IngestionError`). `preflight` re-raises
   that subclass before its `transport` refusal handler and reads the last destination's
   decision from the cache into the admitted receipt; a destination missing from the cache is an
   error rather than a fallback to the requested URL's decision.
3. **New refusal stage names, old ones retained.** New refusals use `hop_robots` and
   `hop_content_signal`; `final_robots` and `final_content_signal` stay in the refusal schema
   enum so refusal receipts written before this change stay valid. `policy.final_robots` is
   removed.
4. **Test doubles take the keyword.** The fake HTTP clients in contract tests accept
   `robot_check=None` and invoke it for a changed `final_url` so the controller passes the
   callback uniformly and the final-destination lookup finds a decision.

## Risks / Trade-offs

- [A redirect destination whose robots.txt is unreachable now refuses before its request] →
  same rule as the requested URL's robots fetch; the refusal is recorded under `hop_robots`.
- [Same-origin path redirects fetch robots.txt again for the new path] → the destination URL is
  a new canonical URL, evaluated once per admission; the requested URL's decision is cached.
- [The callback adds a robots.txt request per new redirect destination origin] → it replaces
  the after-fetch `final_robots` request and checks intermediate hops as well.

## Migration

Refusal receipts written before this change carry `final_robots` or `final_content_signal`;
the schema enum keeps both names. New refusals carry `hop_robots` or `hop_content_signal`.
