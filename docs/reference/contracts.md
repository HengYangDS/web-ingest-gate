---
subject: web-ingest-gate:contracts
role: reference
state: canonical
relations: {}
---

# Contracts

The request contract requires URL, non-empty purpose, mode, page budget, timeout and a caller-owned
staging root. A request is admitted only when it repeats an entry of
`system/policies/authorized-workloads.json` on canonical URL, purpose, mode and page budget, with a
timeout within the entry's bound; the receipt records the `workload_id`. The reviewed declarations
under `system/policies/` and `system/projections/` are read at runtime: `ingestion-policy.json` owns
allowed schemes, allowed media types and the user agent, and `routing.json` owns modes, routes and
per-mode page limits. Every receipt records `policy_version`, the SHA-256 digest of the three
declarations.

Response header names are matched case-insensitively: the gate reads `Location`, `Content-Type` and
the TDM reservation header whatever the server's casing. Admission runs in order: target validation;
allowlist match; robots.txt fetch and evaluation for the requested URL, including the
`Content-Signal` directive; the TDM reservation file of the requested URL's origin; the page request
with every redirect hop validated; media type; the TDM reservation header and HTML meta of the
fetched response. Robots is decided before the page is fetched. Every redirect destination (each new
canonical URL after the requested URL) has its robots.txt and `Content-Signal` evaluated before the
destination request is made; the admitted receipt records the final destination's decision, its
reason, the SHA-256 of the robots.txt bytes read and the crawl delay. A robots.txt response with a
4xx status is an unavailable file: the gate evaluates empty rules with the empty-file digest. A 5xx
status is unreachable: the gate assumes complete disallow and refuses with reason
`robots_unreachable:http_status:<code>`. The robots.txt read is bounded at 512 KiB. The group that
applies is chosen by an exact, case-insensitive match of a robots.txt `user-agent` value against the
gate's product token (the declared user agent before `/`). A value that only contains the token as a
substring, the full user agent including its version and an empty value do not match; every group
naming the token applies, with the allow and disallow rules combined, the last valid `Crawl-delay`
winning and `Content-Signal` merged per signal with the later group winning, and the `*` group
applies when none names the token. `Crawl-delay` is read from the robots.txt group that applies to
the gate's user agent, specific groups before `*`, as whole or fractional decimal seconds (ASCII
digits with an optional decimal fraction, for example `0.5`); a malformed, signed, negative or
non-finite value is ignored. The request timeout is one deadline for the preflight fetch sequence:
the robots.txt fetch, the TDM file fetch, the crawl-delay checks and waits, the page fetch with its
redirect chain and the final-origin TDM file fetch all use the time left in `timeout_seconds`
measured from the start of the preflight fetch sequence (robots.txt and TDM file fetches keep their
15-second cap within that budget). For a browser or crawl request the Firecrawl adapter call
receives the time left in `timeout_seconds` after the preflight fetch sequence and the Firecrawl
topology startup, not a fresh full timeout; topology startup counts against that budget, and when no
time remains the request refuses under `handler` with reason `request_timeout` before the topology
starts, or after tearing down a topology whose startup used the last of the budget. The page-level
robots and TDM checks of a browser or crawl page happen after the adapter call and share one
deadline of `timeout_seconds` measured from the start of that page's checks (each page starts its
own deadline; the page's robots.txt and TDM fetches keep the 15-second cap within that budget). When
`robots.respect_crawl_delay` is true and the robots decision for the requested URL reports a
positive crawl delay, the gate waits that many seconds before the page request and gives the page
fetch the remaining request timeout; a delay that leaves no room within the request timeout refuses
under `robots` with reason `crawl_delay_exceeds_timeout` before the TDM file fetch, and a delay that
no longer fits the budget left after the TDM file fetch refuses with the same stage and reason
before sleeping. For a crawl request the Firecrawl crawl job also receives the admitted robots
decision's positive crawl delay, through the same declaration check, as the top-level `delay` in
seconds between scrapes; when the declaration does not respect crawl delay or the delay is not
positive, the crawl payload omits `delay`. A browser request sends no crawl delay because the
adapter fetches one page. The same rule applies to each redirect destination: after its robots and
`Content-Signal` evaluation, the gate waits the destination's positive crawl delay within the
remaining request timeout after the destination's robots fetch, before the destination request; a
delay that leaves no room in that remaining budget refuses under `hop_robots` with reason
`crawl_delay_exceeds_timeout` and the destination as `page_url`, before the destination request. A
destination already evaluated in the same admission is not fetched again for robots or
`Content-Signal`, but its declared crawl delay is waited before every request to it, including a
redirect back to the requested URL or an earlier hop; when that cached delay leaves no room in the
remaining request timeout the same `hop_robots` refusal applies. The gate reads `Content-Signal`
(search, ai-input, ai-train; yes or no) from the robots.txt group that applies to its user agent,
specific groups before `*`; `ingestion-policy.json` declares the signal it answers to (`ai-input`)
and that a `no` refuses (`respect_no`). A refused signal at preflight writes a refusal receipt under
`content_signal` before the page is fetched; a crawl page's refused signal writes
`page_content_signal` before that page is staged, after the adapter has fetched it. Every staged
receipt records `content_signal` with the signal name, the value (`yes`, `no` or `unspecified`) and
the decision (`allowed`).

The W3C TDM Reservation Protocol is read in its processing order. The origin's
`/.well-known/tdmrep.json` is fetched before the page, and once the page is fetched its final URL
path is matched against the file (first matching rule in array order; `*` wildcard, trailing `$`
anchor, otherwise a prefix; case-sensitive; percent-encoded unreserved characters unencoded and
dot segments resolved before matching; a pattern's `%XX` names that literal character). A
`tdm-reservation` header of every response received, in hop order, then supersedes the file value,
and an HTML `<meta name="tdm-reservation" content="...">` element supersedes the headers. A value
is `1` or `0`; an absent value never resets an earlier one and any other value is treated as unset.
When `ingestion-policy.json` declares `tdm.respect_reservation: true`, a final value of `1` refuses
admission under `tdm`; a cross-origin redirect fetches the final origin's file, and a file fetch
failure other than 404 refuses under `tdm` (`tdm_unavailable:...`). A 404 file is treated as an
empty file. A browser or crawl page whose URL is the fetched final URL reuses the preflight
decision; another page fetches its own origin's file first and applies the file rule only,
refusing under `page_tdm`, because the Firecrawl adapter returns no response headers or HTML.
When `respect_reservation` is false the file is not fetched and admission is not refused. Every
staged receipt records `tdm_reservation` with the value (`1`, `0` or `unspecified`), the deciding
source (`file`, `header`, `meta` or `none`) and the decision (`allowed`), and `tdm_sha256`, the
SHA-256 of the `tdmrep.json` bytes read. The `tdm-policy` ODRL document is not fetched.

Browser and crawl requests are admitted page by page:
each page returned by the adapter is validated for target and robots on its own URL, an admitted
page is staged as its own receipt with `page_index` and `pages_discovered`, and a denied page
writes a refusal receipt. Extracted page content is recorded as `text/markdown`; `application/pdf`
is not an allowed media type and no PDF parser is present.

Public fetches verify TLS against the `certifi` root store that `uv.lock` pins. A host's system
bundle and `SSL_CERT_FILE` decide nothing, so a chain gets the same answer on every host, and a lock
refresh moves the roots.

A static-route receipt also records `raw_body_sha256`, the SHA-256 of the raw HTTP response body
bytes the static extractor read. Browser and crawl receipts omit it: their extracted content comes
from the Firecrawl adapter's text, not from the preflight response bytes the controller held, so
no raw digest names their source. `content_sha256` names the extracted content on every route.

Each redirect destination (another origin, scheme or path) is evaluated for robots.txt and
`Content-Signal` after target validation and before its request; a destination already evaluated
in the same admission (including the requested URL) is not fetched again. A disallowed result or
a failed fetch refuses under `hop_robots`, a refused signal under `hop_content_signal`, with the
destination as `page_url`, and the destination body is never requested. Refusal receipts written
before this change may carry the earlier `final_robots` or `final_content_signal` stages, which
the schema still accepts. The admitted receipt records the final destination's robots decision,
digest, crawl delay and content signal.
A failure raised by the browser or crawl adapter handler (`OSError`, the adapter's `AdapterError`
or a JSON/UTF-8 decoding error) is a refusal under `handler` with reason
`handler_error:<ExceptionType>`, recorded before the `IngestionError` is raised; the exception
text does not enter the receipt. Other exceptions, including the repository's own
`IngestionError`, `DeclarationError`, `RuntimeFailure` and `ValidationFailure`, are not caught
and propagate. A URL that cannot be
parsed (a malformed port or bracketed host) is refused under `target` with
reason `invalid_url`, and the same reason refuses a redirect hop whose `Location` cannot be
parsed; neither the malformed text nor its host enters the receipt. A network or transport
failure during the robots, TDM or page fetch is a refusal under `robots`,
`tdm` or `transport` whose reason names only the exception type
(`network_error:<ExceptionType>`, wrapped as `robots_unavailable:...` or `tdm_unavailable:...`);
no address or transport message enters it. Every admission refusal (target, allowlist, robots,
content signal, tdm, transport, content type, extraction, page budget, handler, page, page target,
page robots, page content signal, page tdm, hop robots, hop content signal) writes a signed,
body-redacted refusal receipt
under `<stage-root>/refusals/` before the request is refused. A refusal receipt always carries the
SHA-256 of the requested URL and, when the refusal names a page URL (the `page_target`,
`page_robots`, `page_content_signal`, `page_tdm`, `hop_robots` and `hop_content_signal` stages), the
SHA-256 of the page URL. It carries a URL itself only when that target passed public-target
validation, so credentials and private targets never appear in it. Refusal receipts are never
promoted.

Tracked schemas under `system/schemas/` govern policy, authorized workloads, routing, staged
receipt, promoted receipt, refusal receipt, bridge manifest and evidence. Stage and bridge writers
validate before writing. Each stage root owns an Ed25519 issuer key at
`<stage-root>/issuer/ed25519.key` (mode 0600) with its public key at `ed25519.pub.pem`. Staged and
promoted receipts carry `issuer_key_id` and `signature` over the canonical JSON of the record
without the signature; `web-ingest verify-receipt` verifies a receipt offline against a public key
file. `web-ingest attest-receipt` derives an in-toto Statement v1 (subject named by `final_url` with
the `content_sha256` digest, the signed receipt as predicate) in a DSSE envelope
(`payloadType: application/vnd.in-toto+json`) signed by the same issuer key over the DSSE
pre-authentication encoding, and `web-ingest verify-attestation` verifies the envelope, statement
type, subject digest and embedded receipt offline against a public key file. Promotion verifies the
signature, admission fields and `policy_version` before promoting and re-signs the promoted
record. Bridge preparation and in-memory delivery verify the promoted receipt against a
caller-supplied public key and refuse a missing, tampered or foreign signature. A duplicate can be
staged for audit but cannot be promoted; promotion and bridge preparation require confirmation.
Receipts make no legal or regulatory claim; losing the issuer key prevents verifying older receipts
from that stage root.

No receipt, refusal receipt, bridge manifest or evidence record may contain body, HTML, Markdown,
raw response, credentials, cookies, authorization values or a private target. Top-level receipt
fields are closed by `additionalProperties: false`, and forbidden keys are refused recursively.
