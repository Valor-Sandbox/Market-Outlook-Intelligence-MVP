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
- The identity is `(source_id, external_id)`. A re-run never inserts duplicates. A change in
  **any** field of the feed payload (title, description, published/updated dates, author, thumbnail,
  …), compared in a key-order-independent JSON form, replaces `metadata` with the latest payload and
  is counted as *updated*. The row's `title`/`description`/`published_at`, the classification and
  `original_metadata` keep the first capture. An identical payload is counted as *skipped*. Regression
  test: `test_non_text_metadata_change_updates_latest_metadata_only` (thumbnail and `updated` cases).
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


### Concurrent syncs of the same source (Phase 1 review)
The daily scheduler and a manual sync can target the same source at the same time.
- **Behaviour: reject.** At most one sync runs per source. A second request is **rejected**, not
  queued and not merged into the running one: the running sync already covers the same feed
  window, and the next scheduled or manual run picks up anything newer.
  - API (`POST /sources/{id}/sync`, inline mode): `409 conflict`, message names the running sync log.
  - Worker (`moi.sources.sync`, celery mode, also used by the scheduler): returns
    `{"status": "already_running", "running_sync_log_id": …}`; no retry, no sync log written.
  - The rejected attempt leaves no `source_sync_logs` row.
- **Mechanism: lease.** The `running` sync log is the lease. Migration `0003` adds the partial
  unique index `uq_source_sync_logs_one_running` on `source_sync_logs(source_id) WHERE status =
  'running'`, so taking the lease is a single atomic INSERT. The lease is committed **before** the
  HTTP call, so no database transaction is open while the feed is fetched (verified by a test that
  checks `pg_stat_activity` for `idle in transaction` during the fetch). The lease ends when the run
  ends as `success`, `partial` or `failed`.
- **Abandoned leases.** A `running` log older than `SYNC_LEASE_TIMEOUT_SECONDS` (default 900 s; a
  sync normally takes seconds, HTTP timeout 15 s) is closed as `failed` / `stale_sync_lease` by the
  next sync, which then proceeds. Migration `0003` closes any pre-existing duplicate `running` rows.
- **Defence in depth.** If an insert still loses a race on `(source_id, external_id)` or
  `(source_id, canonical_url)` (SQLSTATE 23505), the savepoint is rolled back and the item is
  handled once more as existing (updated/unchanged; note "already inserted by a concurrent sync"),
  not counted as failed. Any other database error, including other integrity errors, is still
  counted as *failed*.
- Tests (`tests/test_sync_concurrency.py`, real PostgreSQL, threads, separate connections):
  - one sync holds the lease, a concurrent one is rejected; counters 4/3/0/1/0, then a later run
    4/0/0/4/0, 3 rows, no duplicates;
  - two syncs started simultaneously behind a barrier → exactly one `success`, one rejected;
  - no open transaction during the feed call;
  - abandoned lease expires; live lease is respected;
  - insert race → `success`, 4/2/0/2/0, no failure, no duplicates;
  - other `IntegrityError` → counted as failed (`partial`);
  - API 409 and worker `already_running` when a sync is running.

## GAAC classifier `gaac-rules-1.2`
These rules implement GAAC_PIPELINE §3. Text is compared case- and accent-insensitively.
- **Strong** (title or description): `GAAC` (as a whole word), "Global Asset Allocation Committee",
  "Comitê de Alocação Global".
  - A strong signal in the **title** makes the item **relevant**.
  - A strong signal only in the **description** makes it **relevant** only if the title carries a
    **specific** corroborating signal: global-allocation context or a configured committee
    participant (`TITLE_CORROBORATING_SIGNALS`). Generic committee wording or a meeting/edition
    reference in the title (for example "Reunião do comitê") is **not** enough. Otherwise the item is
    **uncertain** and goes to triage, because the description of unrelated content can just cite the
    committee (for example "na semana passada o Comitê de Alocação Global também comentou…" or a
    playlist link).
- **Complementary** categories:
  - committee wording, excluding Copom ("Comitê de Política Monetária") and FOMC;
  - global-allocation context ("alocação global", "global allocation", …);
  - a meeting/edition reference, or a configured committee participant
    (`scope_config.committee_members`, empty by default; names are never hard-coded).
- **Relevant** also when all three complementary categories are present.
- **Uncertain** (goes to triage): a description-only strong signal as above, two complementary
  categories, or the global-allocation context alone.
- **Irrelevant**: no signal, or only generic committee/meeting wording. Generic XP macro or investment
  videos are never relevant on their own.

### Change log
- `gaac-rules-1.0`: initial rules (any strong signal, title or description → relevant).
- `gaac-rules-1.1` (Phase 1 review, 2026-12-18): incidental mentions. A description-only strong signal
  without any GAAC-related title signal is now `uncertain` instead of `relevant`. Regression tests:
  `test_description_only_strong_mention_goes_to_triage` and
  `test_title_strong_signal_is_relevant_even_with_unrelated_description`.
  - This is stricter than the literal text of GAAC_PIPELINE §3.1 ("título ou descrição"); it only moves
    items from automatic capture to human triage, never the other way. **Accepted by the product
    owner on 2026-12-18** ("description-only GAAC mention goes to triage"); reverting would be a
    one-rule change plus a version bump.
  - Known residual risk: a *title* that merely cites the committee (for example a Morning Call titled
    "o que disse o Comitê de Alocação Global") is still `relevant`. Such an item would be captured,
    but nothing reaches official intelligence without human review (Phase 4).
  - The real December 2026 GAAC video (`cl-REGQonsU`) has the strong signal in its title, so it stays
    `relevant` under 1.1 and 1.2. Items already classified are not re-classified (see Ingestion).
- `gaac-rules-1.2` (Phase 1 review, 2026-12-18): in 1.1 any title signal corroborated a
  description-only strong signal, so generic wording such as "Reunião do comitê" could still promote
  an incidental mention to `relevant`. Now only global-allocation context or a configured participant
  in the title corroborates. Tests: (a) generic title + incidental description mention → `uncertain`
  (`test_description_only_strong_mention_goes_to_triage`); (b) specific title signal + description
  strong signal → `relevant` (`test_specific_title_signal_corroborates_description_strong_signal`);
  (c) strong title signal → `relevant` (`test_strong_title_signal_is_relevant`). 1.2 applies the
  principle the product owner accepted for 1.1 (2026-12-18) more strictly; it adds no new semantics.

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

### Operational security of tokens (mandatory while this mechanism is in use)
- Tokens are **high-privilege credentials**: an administrator token can change sources and start
  syncs. Use them only locally or on an internal network, for development and evaluation.
- Never put a token in logs, URLs/query strings, tickets, chat, commits, screenshots or browser/client
  storage (localStorage, cookies, front-end code). Send it only in the `Authorization: Bearer` header.
  The application never logs the header and the log sanitiser masks `moi_…` tokens and bearer values
  as a safety net, but that is not a reason to paste them anywhere.
- The operator who issues a token stores it in a password manager or secret store and revokes it
  (`revoke-token`) as soon as it is no longer needed or may have leaked. Tokens support an expiry
  (`api_tokens.expires_at`, enforced by the backend), but the CLI does not set one yet, so revocation
  is the operator's responsibility.
- There is **no rate limiting, no lockout and no brute-force protection**. The API is **not ready for
  public exposure**: do not deploy it publicly or open its port beyond loopback/internal networks
  (compose binds to `127.0.0.1` only). No deployment is part of this phase.

The reviewer asked for no insecure temporary authentication. This mechanism has no default
credentials, no shared secret and no plaintext storage, and it is never used in CI with real secrets.
**Decision:** on 2026-12-18 the product owner approved keeping this mechanism until Phase 4. All authorisation
checks are written against roles (`require_roles`) and do not depend on how a user authenticates, so
replacing the mechanism later does not change them.

## Live validation of the real XP feed (requested in the Phase 1 review) — PASSED 2026-12-18
**Passed on 2026-12-18T18:16Z**, real external call, no mocks, after the product owner approved
allowing `www.youtube.com` in the cloud environment's network settings (18:16Z). Command (from
`services/api`, local dev database `moi_live` created empty and migrated 0001→0002):
`python -m app.tools.live_feed_check --persist --output live_feed_report.json`, exit code 0.
Full sanitised report: [docs/evidence/phase1_live_xp_feed_2026-12-18.json](evidence/phase1_live_xp_feed_2026-12-18.json).
- HTTP: `GET https://www.youtube.com/feeds/videos.xml?channel_id=UCf15n72n6pV0RK6-GOi1s1Q` → **200**
  at 18:16:12Z. **15 entries**, published 2026-12-08T11:54Z to 2026-12-18T11:51Z, all with channel id
  `UCf15n72n6pV0RK6-GOi1s1Q`.
- Reference video **`cl-REGQonsU` found**: "Comitê de Alocação Global | Dezembro 2026", published
  2026-12-09T15:23:37Z. Classifier `gaac-rules-1.2` → **relevant**, reason "Strong GAAC signal
  (comite_de_alocacao_global) in description and title"; signals: strong + committee wording +
  global-allocation context in both title and description. The other 14 entries (Morning Call, Expert
  Drops, Econocast, etc.) → irrelevant; none uncertain.
- Persisted in the local dev database: record `cl-REGQonsU`, `relevant`, `captured`,
  `content_type=committee_transcript`, canonical URL `https://www.youtube.com/watch?v=cl-REGQonsU`,
  `original_metadata.title` = the feed title.
- Sync 1: discovered 15, new 15 (relevant 1, irrelevant 14), updated 0, skipped 0, failed 0, success.
  Sync 2 (real call again): discovered 15, new 0, updated 0, skipped 15, failed 0, success.
  `content_items`: 15 rows, 15 distinct video ids, 15 distinct canonical URLs (no duplicates);
  `last_seen_at` advanced on sync 2 while `created_at` stayed.
- Only public metadata was read. No video, audio, captions or transcripts were downloaded; no
  credentials, cookies or API key were used; cost zero. The report contains no headers or cookies.

Earlier attempt, before the network change (2026-12-18T17:55Z): failed at the environment's egress
proxy (CONNECT to `www.youtube.com:443` refused with 403; no HTTP response; DNS/TLS never reached);
reported as failed, not replaced by fixtures.

To repeat the check elsewhere (e.g. the product owner's machine):
```bash
cd services/api
# requires uv (https://docs.astral.sh/uv/) or the Docker stack below
uv run python -m app.tools.live_feed_check --output live_feed_report.json            # fetch + classify only
# with a local dev database (never production):
DATABASE_URL=postgresql+psycopg://moi:moi@localhost:5432/moi uv run alembic upgrade head
DATABASE_URL=postgresql+psycopg://moi:moi@localhost:5432/moi \
  uv run python -m app.tools.live_feed_check --persist --output live_feed_report.json
# or: docker compose up -d postgres migrate && docker compose run --rm api \
#       python -m app.tools.live_feed_check --persist
```

The tool (`app/tools/live_feed_check.py`) uses the production connector and sync code unchanged and
reports: HTTP status and UTC time (from httpx's own request log), number of entries, every title,
video ID and publication date, whether `cl-REGQonsU` is present (and, if not, the oldest entry date to
tell a window roll-off from a channel mismatch), the classifier's status, reason, version and signals
for it, and with `--persist` the created record plus the counters of two consecutive syncs and a
duplicate check. It records no headers, cookies or tokens, needs no credentials and costs nothing.
CI never runs it against YouTube; `tests/test_live_feed_check.py` covers it with mocked transports.

## Known limitations
- **Feed window.** The public feed lists only the ~15 latest uploads. For the XP channel that was about
  10 days on 2026-12-18 (investigation doc). Consequences:
  - the daily scheduled sync (Celery beat, `SCHEDULED_SYNC_HOUR_UTC`) must keep running; a gap longer
    than the window can make a monthly GAAC video fall out of the feed and never be discovered;
  - there is **no automatic backfill** of older videos;
  - manual registration of a video by URL is only a **future proposal** (investigation doc) and is
    **not implemented**; it needs product-owner approval first.
- Evidence scope: the fictional fixture runs prove pipeline logic only. The real-channel evidence is
  the live validation above (one fetch + two syncs on 2026-12-18 into a local dev database, through
  the CLI tool). The Docker stack's API/worker path has not been run against the real feed; it uses
  the same connector and `run_sync` code.
- The live result reflects the feed on 2026-12-18 only. A GAAC video whose title does not carry a
  strong signal would be classified differently; future months must still be watched in triage.
- `updated_at` is maintained by the ORM; raw SQL updates do not bump it.
- There is no UI yet (Phase 5). Everything is available through the API and OpenAPI docs.
