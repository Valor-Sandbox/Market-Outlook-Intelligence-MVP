# UX and Design System Specification

## 1. Design intent
Create a sophisticated institutional investment-intelligence workspace with the visual restraint of a global asset manager/private bank research terminal. The product should feel analytical, reliable and calm—not like a consumer trading app.

## 2. Theme
Dark-first:
- App background: near-black navy.
- Main surfaces: dark navy/graphite.
- Elevated surfaces: slightly lighter blue-gray.
- Text: high-contrast off-white.
- Secondary text: cool gray.
- Positive: green.
- Negative: red.
- Neutral: gray.
- Informational/interactive: blue/cyan.

Define colors as design tokens; do not scatter raw hex values throughout components. Ensure WCAG contrast for text and controls. Do not rely on color alone to communicate sentiment.

## 3. Layout
- Desktop-first, responsive down to tablet.
- Persistent left navigation on desktop.
- Compact header with page title, period selector, language and user menu.
- Main content uses a 12-column responsive grid or equivalent.
- Cards have consistent spacing, restrained borders and clear hierarchy.
- Dense data tables remain readable with sticky headers and useful filters.
- Avoid gratuitous gradients, excessive shadows, oversized headings and decorative charts.

## 4. Navigation
- Executive Dashboard
- Institutions & Sources
- Source Reports
- Comparative Intelligence
- Historical Intelligence
- Consolidated Outlook
- Review Center
- Settings

Navigation visibility may depend on role, but API permissions remain authoritative.

## 5. Dashboard composition

### Header
Current reporting period/as-of date, data cutoff and last successful update. Coverage count only when grounded in actual records.

### Market Overview
Macro theme tabs: Growth, Inflation, Monetary Policy, Liquidity. Region filters: US, Europe, China, Emerging Markets. Quantitative indicator tiles show value, unit, observation date, source and lag. Institutional view panel is visually distinct from quantitative indicators.

### Global Asset Allocation
Asset-class matrix with rows by class/subclass and columns by institution or aggregated direction. Display direction, conviction and horizon. Missing data is a distinct empty/not-mentioned state, not neutral.

### Institutional Conviction Map
Heatmap with explicit legend and coverage. Selecting a cell opens institution-level breakdown and evidence. No composite score without visible formula and coverage.

### Changes in View
Timeline with previous/current state, change type and dates. Link both prior and current source reports. Clearly mark whether change is explicit, normalized or uncertain.

### Risks & Opportunities
Separate risks from opportunities. Display source count and evidence. Probability/impact only when available and attributable.

### Latest Intelligence
Table/list with institution, title, content type, publication date, capture date, workflow status and reviewer action. Filters for institution, content type, period and status.

## 6. Source report page
Recommended sections:
1. Source metadata and original link.
2. Transcript/document viewer.
3. AI executive summary and limitations.
4. Macro views.
5. Asset allocation views.
6. Risks and opportunities.
7. Scenarios and indicators to monitor.
8. Evidence drawer with quote and location.
9. Model/prompt/schema metadata.
10. Review controls and history.

Selecting evidence should navigate to transcript segment/timestamp or PDF page where possible.

## 7. Review Center
- Queue with pending age and priority.
- Detail pane with original transcript and structured AI result side by side.
- Evidence links beside each claim.
- Field-level provenance labels: explicit / normalized / inferred / not available.
- Extraction confidence must not be displayed as institution conviction.
- Approve, reject and request changes actions require confirmation and comment where appropriate.
- Never hide limitations or validation warnings.

## 8. States and feedback
Every data-driven screen implements loading, empty, no coverage/not mentioned, error with safe retry, partial data, stale data where relevant and permission-denied states.

Do not fill empty charts with fabricated values. If demo fixtures are used, display a persistent “Dados fictícios / Demo data” label.

## 9. Charts and data visualization
- Use chart types that match data; avoid 3D and decorative gauges.
- Always show time period, unit, source and legend.
- For categorical sentiment distributions, show counts/percentages and denominator.
- For historical changes, use timelines or slope comparisons with dates.
- For cross-institution comparison, expose included institutions and excluded/non-comparable views.
- Avoid presenting a composite index as consensus.
- Support tooltips and accessible text alternatives.

## 10. Localization and accessibility
- Portuguese and English.
- Preserve source-language quote alongside any translation.
- Dates, numbers and currency localized in presentation, while storing canonical values.
- Keyboard navigation, semantic labels, visible focus and accessible contrast.
