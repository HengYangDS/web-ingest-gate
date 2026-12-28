# Design

## Context

See [proposal.md](proposal.md). Admission currently reads robots.txt (including `Content-Signal`)
before the page fetch, then fetches the page and checks the media type. The W3C TDM Reservation
Protocol (Community Group Final Report, 2024-05-10) declares `tdm-reservation` (`1` rights
reserved, `0` not reserved) in three places with a fixed precedence: the origin's
`/.well-known/tdmrep.json` first, then the response header of the fetched resource, then an HTML
`<meta name="tdm-reservation">` element; an absent value never resets an earlier one, and any value
other than `1` or `0` is a protocol error treated as unset.

## Goals / Non-Goals

**Goals:**

- Apply the TDM file, header and HTML meta precedence to an admission decision and record the
  evaluated value, its source and the file digest in the receipt.

**Non-Goals:**

- Fetching or parsing the ODRL `tdm-policy` document; the gate refuses a reservation of `1` and
  does not negotiate a licence.
- EPUB and PDF metadata; neither is an allowed media type.
- Response headers and HTML meta of browser and crawl pages beyond the preflight response of the
  requested URL; the Firecrawl adapter returns extracted text only and the file rule is applied per
  page URL.

## Decisions

1. **One pure evaluator in `policy.py`.** `evaluate_tdm` takes the file text, URL and optional
   response headers, HTML and content type, and returns a `TdmDecision(allowed, value, source,
source_digest)`. It parses `tdmrep.json` as a JSON array of rules and matches the canonical URL
   path (dot segments resolved, percent-encoded unreserved characters unencoded, a pattern's `%XX`
   naming a literal character) case-sensitively in array order (the first matching rule is the
   most specific; `*` matches any run of characters, a trailing `$` anchors the end, otherwise the
   pattern is a prefix). It then folds a valid header value of each response layer in order and a
   valid HTML meta value. `value` is `1`, `0` or `unspecified`; `source` is `file`, `header`,
   `meta` or `none`. `allowed` is false only when the declaration sets `respect_reservation` and
   the value is `1`.
2. **`tdm_reservation` and `tdm_sha256` are required receipt fields.** Every staged receipt records
   the evaluated `tdm_reservation` object with the closed `decision: allowed` const, like
   `content_signal`, and `tdm_sha256` names the `tdmrep.json` bytes (the empty digest when the file
   is absent with 404). Promotion refuses a record whose decision is not allowed.
3. **Transport fetches the file like robots.txt.** `SafeHttpClient.fetch_tdm` GETs
   `<scheme>://<netloc>/.well-known/tdmrep.json` through the same public-address admission and
   redirect rules, returns the decoded text and digest of the bytes, treats 404 as an empty file
   and raises `tdm_unavailable:<exc>` for any other failure, which refuses admission under `tdm`.
4. **Precedence on redirect and crawl pages.** The origin file is fetched before the page and the
   decision is taken after the fetch: the file rule matches the final URL path (a cross-origin
   redirect fetches the final origin's file), then the `tdm-reservation` header of every response
   hop in order (the fetch keeps each hop's headers), then the HTML meta, and the result refuses
   if still `1`. A crawl page whose canonical URL is the fetched final URL reuses that preflight
   decision; another page fetches the file of its own origin and applies the file rule only. When
   `respect_reservation` is false the file is not fetched and admission is not refused.
5. **Declaration lives in a new top-level `tdm` block.** `ingestion-policy.json` gains
   `tdm.respect_reservation`; `declarations.tdm()` validates it and raises `DeclarationError` on a
   missing or non-boolean value. `policy_version` changes with the declaration, so receipts staged
   under the previous policy are not promoted, as before.

## Risks / Trade-offs

- [A browser or crawl page's own header or meta is not read] → stated as the adapter boundary; the
  start URL's preflight response and each page's origin file still apply.
- [A cross-origin redirect reads the final origin's file in addition to the requested origin's] →
  one extra file fetch only when an origin changes; the robots fetch still reads the requested
  origin before the page fetch.

## Migration

No stored receipt is rewritten. Staged receipts from the previous policy are not promoted because
their `policy_version` differs; the new required fields exist on every receipt staged under this
policy.
