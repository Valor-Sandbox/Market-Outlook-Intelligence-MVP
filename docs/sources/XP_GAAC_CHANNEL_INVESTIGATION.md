# Investigation — XP official YouTube channel for GAAC (decision D1)

**Status:** **confirmed by the product owner on 2026-12-18**: `https://www.youtube.com/channel/UCf15n72n6pV0RK6-GOi1s1Q` opens XP's official page. Nothing is hard-coded: the
channel is configured as a source through the API by an administrator.
**Date of investigation:** 2026-12-18 (UTC).

## Question
Which stable YouTube channel identifier (`UC…`) should the GAAC source use? The product owner named the
handle `https://www.youtube.com/@XP_Oficial`. A handle can change, so discovery needs the permanent
channel ID instead.

## Method
The cloud development environment cannot reach youtube.com (blocked by its network policy). The pages
were read in the product owner's own desktop browser, through Claude's built-in browser pane. Only
public page metadata was read: no login, no API key and no paid service.

## Evidence

| # | Source checked | What it shows |
|---|---|---|
| E1 | `https://www.youtube.com/@XP_Oficial`: `<link rel="canonical">` | `https://www.youtube.com/channel/UCf15n72n6pV0RK6-GOi1s1Q` |
| E2 | Same page: `externalId` in the page data and the `application/rss+xml` link | `UCf15n72n6pV0RK6-GOi1s1Q`; feed `https://www.youtube.com/feeds/videos.xml?channel_id=UCf15n72n6pV0RK6-GOi1s1Q`; `og:title` = "XP" |
| E3 | Reference video `https://www.youtube.com/watch?v=cl-REGQonsU` (given in GAAC_PIPELINE.md) | Title "Comitê de Alocação Global \| Dezembro 2026"; published 2026-12-09; owner channel name "XP"; `channelId` = `UCf15n72n6pV0RK6-GOi1s1Q` |
| E4 | Public feed for that channel ID (HTTP 200) | 15 entries published 2026-12-08 to 2026-12-18. The reference video is one of them. Each entry's `yt:channelId` is the same ID |

E1–E4 are consistent: the handle, the reference GAAC video and the feed all point to
**`UCf15n72n6pV0RK6-GOi1s1Q`**.

## What this does not prove
- That XP has no other official channel that also publishes GAAC content. We only checked the handle
  the product owner gave and the reference video.
- That every future GAAC video will be published on this channel.

## Findings that matter for the design
1. **The feed window is short.** The 15 entries covered only ~10 days, because the channel publishes
   about daily (Morning Call, Expert Drops, Econocast, etc.). A monthly GAAC video stays in the feed for
   roughly 1–2 weeks. The daily scheduled sync must keep running. If sync stops for more than about a
   week, a month's GAAC video can be missed. The feed also cannot backfill earlier months.
2. **Classification on the real feed.** In the 15 entries, only the reference video contained any GAAC
   signal: "Comitê de Alocação Global" in both title and description. No other title or description
   contained "GAAC", the committee name, "alocação global", committee wording or meeting wording. The
   classifier unit tests use title patterns like these, with dates changed and the fixtures labelled
   FICTIONAL.
3. **The reference video's title does not contain the word "GAAC".** It uses "Comitê de Alocação
   Global". This confirms the GAAC_PIPELINE rule that classification cannot rely on the acronym alone.

## Confirmation
On 2026-12-18 the product owner opened `https://www.youtube.com/channel/UCf15n72n6pV0RK6-GOi1s1Q` and confirmed
that it is XP's official page. That makes it the GAAC source channel. It remains configuration: an administrator
registers it through the API (README → "Fase 1 — caminho de demonstração"), with no code change.

## Proposal (not implemented): backfill of earlier GAAC months
The feed cannot reach older videos, and the API-key route is excluded (D2). A free and legitimate option
is an administrator action to register a known video URL manually. The metadata would come from the
video page or be typed in by the administrator. It needs product-owner approval because it adds a manual
ingestion path.
