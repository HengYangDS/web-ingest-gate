# Design

## Context

See [proposal.md](proposal.md). `RawHttpResponse.headers` and `HttpFetch.headers` are plain dicts
built from the server's header casing (`default_transport` copies `response.headers.items()` as
received), and injected transports in tests provide their own dicts. Four runtime call sites
looked up a fixed capitalisation: `Location` in `transport.fetch`, `Content-Type` in
`controller.preflight` (media-type check and static receipt), and `Content-Type` in
`tdm.final_tdm_decision` (HTML meta applies only to `text/html`). `tdm._tdm_header_value` already
compared names case-insensitively.

## Goals / Non-Goals

**Goals:**

- Read response headers by name without regard to case at every runtime call site.

**Non-Goals:**

- Lower-casing stored header keys or changing `RawHttpResponse`/`HttpFetch` shapes.
- Combining duplicate header lines or parsing header value parameters beyond what exists.

## Decisions

1. **One helper, `header_value(headers, name)`, in `contracts.py`.** It returns the first value
   whose key lower-cases to `name.lower()`, or `None`. The module already owns the response
   contracts; no new module is needed. `tdm._tdm_header_value` becomes a thin wrapper that strips
   and validates the returned value.
2. **Read at the call sites, not on storage.** Stored `headers` stay as received; tests and
   callers that construct `HttpFetch` with any casing keep working, and the receipt fields are
   unchanged.

## Risks / Trade-offs

- [Duplicate headers with different casing collapse to the first match] → dictionaries already
  held one value per exact key; the helper picks the first match, same as before for one header.

## Migration

No stored receipt changes; `policy_version` does not change.
