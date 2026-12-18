# Product Blueprint — Market Outlook Intelligence

**Product owner:** Valor / International Investment Committee  
**Product role:** institutional research intelligence and decision support  
**Initial source:** XP Global Asset Allocation Committee (GAAC)  
**Status:** approved product direction; implementation specification

## 1. Product vision
Market Outlook Intelligence transforms fragmented institutional market commentary into a structured, attributable and historically comparable intelligence layer. It should let an investment professional quickly answer:
1. What are selected institutions saying about the global macroeconomic environment?
2. What is their directional view by asset class, region and investment theme?
3. How strong is their stated conviction, and over what horizon?
4. What has changed since the previous publication or review period?
5. Where do institutions agree, disagree or remain silent?
6. Which risks, opportunities and indicators are being highlighted?
7. What original evidence supports every material conclusion?

The product organizes what sources say. It does not decide what Valor should invest in.

## 2. Product boundaries

### In scope
- Source and institution registry.
- Scheduled discovery and ingestion of selected public/institutionally authorized sources.
- Original document/video metadata and controlled storage of permitted source artifacts.
- Transcript/document extraction and segmentation.
- AI-assisted structured extraction with evidence and provenance.
- Human review and approval.
- Institutional sentiment and allocation views.
- Cross-institutional comparisons and historical changes.
- Executive dashboard and source-level intelligence.
- Monthly consolidated Market Outlook in interactive and PDF formats.
- Macro indicator observations from appropriately licensed/open sources.
- Role-based access, audit trail, versioning and operational monitoring.

### Explicitly out of scope for MVP
- Trade execution, brokerage connectivity, account access or order routing.
- Automated portfolio weights or individualized investment recommendations.
- A black-box composite sentiment score used as a decision rule.
- Real-time market data requiring Bloomberg, LSEG, FactSet or other unconfirmed paid entitlements.
- Automatic approval or publication by AI.
- Automated internal investment-thesis changes.
- Broad crawling of all financial content on the internet.
- Full PPTX generation and email distribution (later phases).

## 3. Users and permissions

### Administrator
Create/edit/activate/deactivate institutions and sources; configure URLs, channel IDs, scope, content types and cadence; manage users, roles and system settings; inspect sync/processing failures. Privileged actions must be audited.

### Reviewer
Review source content, transcripts, AI summaries, views and evidence; correct structured fields while preserving original AI output; approve, reject or request changes; provide comments. Every decision is versioned/auditable.

### Committee Member
Read published dashboards, approved source intelligence, comparisons and reports; drill down from conclusions to institution, publication and evidence. No source administration or approval permissions by default.

Users may hold multiple roles. Backend RBAC is authoritative.

## 4. Information architecture
Primary navigation:
1. Executive Dashboard
2. Institutions & Sources
3. Source Reports
4. Comparative Intelligence
5. Historical Intelligence
6. Consolidated Outlook
7. Review Center
8. Settings

Implement only screens needed for the first vertical slice, then expand in backlog order.

## 5. Executive Dashboard

### 5.1 Market Overview
Combine quantitative macro indicators and institutional interpretation in one area, but visually distinguish the data types.

Themes: Growth, Inflation, Monetary Policy, Liquidity.  
Regions: United States, Europe, China, Emerging Markets.

Potential indicators: GDP and nowcasts where available; PMI; CPI, Core CPI, PCE and inflation expectations; Fed, ECB and PBoC policy rates; central-bank balance sheets; financial conditions and global liquidity.

Every quantitative observation must show source, observation date, publication date if different, frequency, lag, unit, methodology and access/license notes. Never imply real-time freshness when data is delayed.

### 5.2 Global Asset Allocation
Top-level classes: Equities, Fixed Income, Commodities, Real Estate, Cash & Liquidity, Alternatives.

Subclasses, only when the source explicitly supports them:
- Equities: Large Cap, Small Cap, Growth, Value, Quality.
- Fixed Income: Government Bonds, Investment Grade, High Yield, Emerging Market Debt, Inflation-Linked.
- Commodities: Energy, Industrial Metals, Precious Metals, Agriculture.
- Real Estate: REITs, Listed Real Estate.
- Cash: USD, EUR, Other Currencies.
- Alternatives: Hedge Funds, Private Equity, Private Credit.

Each view includes direction, conviction, horizon, institution, publication date, rationale, evidence and history. Never manufacture subclass granularity.

### 5.3 Institutional Conviction Map
- Conviction heatmap by topic, region and asset class.
- Institution-level comparison and drill-down.
- Consensus and divergence with visible coverage.
- Show how many institutions expressed a comparable view.
- Do not calculate a simple average across non-equivalent views.

### 5.4 Changes in View
Recent changes, conviction upgrades/downgrades, new views, reversals and historical timeline. Each change shows previous/current state, dates, source publications and evidence supporting both sides. Silence is not a change and not confirmation of the previous view.

### 5.5 Risks & Opportunities
Macro risks, market risks, investment opportunities and emerging themes. Consolidate across institutions with drill-down. Probability and impact are shown only when explicitly supported.

### 5.6 Latest Intelligence
For each item show institution, content type, publication/capture dates, processing/review status, URL, summary and review action where authorized.

Workflow: Captured → Processing → Pending Review → Approved → Published. Rejected or unapproved analyses must not enter official outputs.

## 6. Core modules

### Institutions & Sources
Institution profile, source channels, source type, URL, external channel/source ID, content types monitored, schedule, active status, last check and last successful sync. Source configuration is Administrator-only. Multiple sources may belong to one institution.

### Source Reports
Individual analysis page: original metadata/link; transcript/document viewer with timestamps/pages; executive summary and limitations; macro views; asset allocation views; risks/opportunities; scenarios and indicators; evidence quotes linked to source segment/page/time; AI provider/model/prompt/schema versions; review status/history.

### Comparative Intelligence
Compare selected institutions only for equivalent topic, region, asset class and horizon. Show aligned/divergent views, coverage, excluded/non-comparable views and methodology. Missing coverage is not neutral.

### Historical Intelligence
Institution-specific timeline. Snapshots are append-only. Identify new view, direction/conviction/horizon/rationale change, reversal or no material change. Comparisons must be semantically comparable and retain evidence.

### Consolidated Outlook
Monthly executive report generated as draft from approved analyses only:
1. Executive Summary
2. Global Macro Outlook
3. Global Asset Allocation
4. Regional Outlook
5. Institutional Consensus & Divergence
6. Changes in Conviction & Sentiment
7. Key Risks & Opportunities
8. Indicators to Monitor
9. Sources & Evidence

Deliverables: interactive report and downloadable PDF for MVP. Portuguese and English. Generate after period close; human review and approval required.

### Review Center
Pending queue; compare AI output against transcript; inspect evidence and provenance field by field; approve/reject/request changes. Human edits are separately recorded. A new analysis run requires its own approval.

### Internal Macro Investment Thesis — future phase
Separate from External Market Intelligence. It will hold Valor's own base/alternative scenarios, assumptions, supporting/opposing arguments, risks, triggers, horizon, internal conviction, owner, date, evidence and version history. AI may flag contradictions/questions; it cannot modify or approve the thesis. Do not build before external intelligence is stable.

## 7. Intelligence taxonomy

Epistemic type:
- FACT_OR_OBSERVATION
- MARKET_EXPECTATION
- INDIVIDUAL_OPINION
- COMMITTEE_CONSENSUS
- FORMAL_DECISION
- RECOMMENDATION
- SYSTEM_INFERENCE

Direction: very_negative, negative, neutral, positive, very_positive.  
Conviction: low, moderate, high.  
Horizon: short_term, medium_term, long_term.  
Provenance status per normalized field: explicit, normalized, inferred, not_available.

Keep source wording separately from normalized values. Distinguish institutional conviction from model extraction confidence. Do not infer conviction from rhetorical strength. Unsupported fields remain unavailable/null.

## 8. Institutional Sentiment Monitor
Show current direction distribution by theme/region/asset class; changes versus previous month/history; institution-level divergence; conviction distribution; horizon; coverage count and named institutions; evidence links.

An optional directional index (-1 to +1) may be considered only after validating methodology and must always accompany distribution, coverage, conviction, horizon, date and method. First version prioritizes categorical distributions, not a composite score.

## 9. Source strategy
First connector: XP GAAC YouTube content only. Reference video supplied by product owner:
https://www.youtube.com/watch?v=cl-REGQonsU

Discovery must use the official channel identifier once confirmed. Relevance detection uses title, description, explicit committee terminology, meeting context and participants. Do not rely only on acronym in title; do not classify generic macro videos as GAAC.

Future candidates: High Convictions, Mensaia (exact identity and URL must be confirmed), BlackRock and other selected institutional sources. Add incrementally after GAAC flow is proven. Do not invent URLs or claim a connector is available until tested.

Content types: committee_transcript, institutional_outlook, high_conviction_views, asset_class_positioning, research_report, market_commentary.

## 10. Data and evidence principles
Preserve source metadata and original assets where legally/contractually permitted. Store transcript/document versions and segments. Preserve timestamps, page numbers, sections and speaker only when available. Deduplicate by external IDs, canonical URLs and hashes. Record publication date separately from capture/processing date. Every material claim has evidence. Never create a quotation that does not exist. If transcript unavailable, record limitation and allow permitted manual upload or retry. Historical analyses/reports are immutable; corrections create new versions.

## 11. Operational workflow
1. Scheduler starts source sync.
2. Connector discovers candidate content.
3. Relevance classifier marks relevant / uncertain / irrelevant and records reasons.
4. Ingestion stores metadata and permitted assets.
5. Transcript/document extraction runs.
6. Segmentation preserves traceable locations.
7. AI extraction produces structured output.
8. JSON Schema and business-rule validation run.
9. Valid analysis is stored and queued for review.
10. Reviewer approves/rejects/requests changes.
11. Only approved analysis updates official dashboards/comparisons/reports.
12. Monthly report draft is generated from approved analyses and routed for review.

Pipeline must be idempotent, observable, retryable and resilient to one item's failure.

## 12. Visual design direction
Sophisticated institutional terminal/private-bank research aesthetic. Dark theme: near-black navy background, graphite/navy cards, high-contrast light typography. Semantic colors: green positive, red negative, gray neutral, blue/cyan informational. Dense but readable hierarchy; avoid decorative chart clutter. Separate institutional opinion, quantitative observation and system inference. Every heatmap/score has legend, coverage and methodology. Desktop-first responsive layout. All demo data visibly marked fictional.

## 13. Languages and reporting
Platform and reports in Portuguese and English. Preserve original source language and quote. Store normalized taxonomy in language-neutral enums. Translations never replace original text/evidence. PDF is MVP; PPTX and email are later.

## 14. Product success criteria
The team can reliably discover relevant GAAC publications; trace every published view to original evidence; distinguish explicit views from AI normalization/inference; review/approve outputs; inspect changes over time; compare only comparable views and understand coverage; produce a defensible monthly outlook from approved material; and operate without fabricated or silently inferred information.
