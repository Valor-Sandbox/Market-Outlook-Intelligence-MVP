# Phase 1 — Source registry and GAAC discovery: decisions, rules and limitations

**Branch/PR:** `claude/phase1-source-registry`, stacked on PR #1. **Date:** 2026-12-18.

## Decisions applied (recorded on PR #1)
- **P1** (approved): every content item stores `relevance_reason`, `relevance_signals` (name, kind,
  field, matched text), `classifier_version` and `classified_at`.
- **P2** (approved): sync logs count `items_discovered`, `items_new`, `items_updated`, `items_skipped`
  and `items_failed`. They also store `triggered_by`, the new items by relevance and up to 50 per-item
  issues.
- **P3** (approved): `original_metadata` is the immutable first capture, `metadata` holds the latest
  feed payload, and `last_seen_at` is set on every sync. `UNIQUE (source_id, canonical_url)` is added
  (rule below).
- **D1:** the channel is not hard-coded. Evidence for confirmation is in
  `docs/sources/XP_GAAC_CHANNEL_INVESTIGATION.md`.
- **D2:** discovery uses only the public channel feed. There is no Google Cloud project, no API key and
  no cost. `YOUTUBE_API_KEY` stays unused.
- **D3:** no transcript code in this phase. Nothing downloads video, audio or captions.

## Canonical URL rule (P3)
`canonical_url = https://www.youtube.com/watch?v=<video_id>`. It is derived only from the feed's
`yt:videoId` (11 characters `[A-Za-z0-9_-]`) and never from the entry link. It is therefore 1:1 with
`external_id`. The new unique constraint cannot merge two distinct videos, and URL variants (`youtu.be`,
`m.youtube.com`, `&t=`, tracking parameters) cannot create duplicates. `canonical_url` is `NOT NULL` in
the schema. An entry without a valid video ID is counted as *skipped* with a reason and is not stored.
Tests: `test_canonical_url_is_derived_from_video_id_only`,
`test_same_canonical_url_with_another_external_id_is_rejected_by_the_database`,
`test_rerun_is_idempotent_and_preserves_original_capture`.

## Idempotency and failure isolation
- The identity is `(source_id, external_id)`. A re-run never inserts duplicates. A changed
  title/description updates `metadata` (counted as *updated*). The row's `title`/`description` and
  `original_metadata` keep the first capture.
- Each item has its own savepoint. A failing item is counted as *failed* and the sync ends as
  `partial`. The next sync picks the item up again.
- Classification happens once, at first capture. It is never re-run silently. Changes go through
  human triage, and the previous machine classification is kept in the audit event.
- A connector failure leaves a `failed` sync log with `error_code`, the message and `retryable`. The
  worker retries transient errors (network, 429, 5xx) up to 3 times with exponential backoff and
  jitter. Permanent errors (404, invalid feed, invalid channel) are not retried.
- Only `relevant` items become `captured`. Uncertain and irrelevant items stay `discovered`, with
  metadata only. They are kept so that classifications can be audited and triaged, and nothing further
  is processed for them.

## GAAC classifier `gaac-rules-1.0`
These rules implement GAAC_PIPELINE §3. Text is compared case- and accent-insensitively.
- **Strong** (title or description): `GAAC` (as a whole word), "Global Asset Allocation Committee",
  "Comitê de Alocação Global". Any strong signal makes the item **relevant**.
- **Complementary** categories:
  - committee wording, excluding Copom ("Comitê de Política Monetária") and FOMC;
  - global-allocation context ("alocação global", "global allocation", …);
  - a meeting/edition reference, or a configured committee participant
    (`scope_config.committee_members`, empty by default; names are never hard-coded).
- **Relevant** also when all three complementary categories are present.
- **Uncertain** (goes to triage): two complementary categories, or the global-allocation context alone.
- **Irrelevant**: no signal, or only generic committee/meeting wording. Generic XP macro or investment
  videos are never relevant on their own.

Any rule change must bump `CLASSIFIER_VERSION`.

## Access control (approved by the product owner on 2026-12-18 until Phase 4)
Phase 1 needs "Administrator-only source create/edit/activate/deactivate". This PR therefore includes
a **minimal bearer-token mechanism**, used until the Phase 4 identity decision (D4):
- Tokens are random (256-bit) and shown once by the CLI (`python -m app.cli create-user | issue-token |
  revoke-token`). Only their SHA-256 hash is stored, and tokens can be revoked or given an expiry.
- Every request is authorised in the backend by role: `administrator` for registry mutations and sync;
  `reviewer`/`administrator` for the content inventory, sync logs and triage; any authenticated user for
  reading institutions and sources.
- Token issuance, user creation, source changes, syncs and triage decisions are written to
  `audit_events`.
- Not included: login UI, passwords, SSO, rate limiting, token rotation policy.

The reviewer asked for no insecure temporary authentication. This mechanism has no default
credentials, no shared secret and no plaintext storage, and it is never used in CI with real secrets.
**Decision:** on 2026-12-18 the product owner approved keeping this mechanism until Phase 4. All authorisation
checks are written against roles (`require_roles`) and do not depend on how a user authenticates, so
replacing the mechanism later does not change them.

## Known limitations
- The feed lists only the ~15 latest uploads (see the investigation doc). There is no backfill.
- The cloud dev environment cannot reach youtube.com, so a live sync was **not** executed end-to-end
  from here. In the Docker stack, a sync of the real channel is recorded as `failed` /
  `transient_connector_error` and retried, as designed. The full pipeline was verified end-to-end with
  the fictional fixture feed served locally. The real feed's structure and content were inspected in
  the product owner's browser (investigation doc).
- `updated_at` is maintained by the ORM; raw SQL updates do not bump it.
- There is no UI yet (Phase 5). Everything is available through the API and OpenAPI docs.
