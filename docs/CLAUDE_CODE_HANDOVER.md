# Claude Code Handover — Market Outlook Intelligence

**Repository:** https://github.com/Valor-Sandbox/Market-Outlook-Intelligence-MVP  
**Product owner:** Valor  
**Planner / product architect:** ChatGPT  
**Implementation agent:** Claude Code  
**Initial source:** XP GAAC YouTube content  
**Handover status:** ready for engineering assessment and phased execution

## 1. Mission
Build the Market Outlook Intelligence product described in this repository. You are the implementation agent, not the product owner. The product decisions and constraints are documented. Do not reinterpret the project as a generic market dashboard, generic RAG chatbot, automated investment adviser or trading system.

Your first responsibility is to inspect the actual codebase, reconcile existing draft artifacts and implement a reliable end-to-end GAAC workflow in small phases.

## 2. Read in this order
1. CLAUDE.md — mandatory project instructions.
2. docs/PRODUCT_BLUEPRINT.md — product scope, modules, users and behavior.
3. docs/TECHNICAL_IMPLEMENTATION_PLAN.md — architecture and engineering constraints.
4. docs/DELIVERY_BACKLOG.md — implementation sequence and acceptance criteria.
5. docs/UX_AND_DESIGN_SYSTEM.md — visual and interaction requirements.
6. docs/PRODUCT_AND_TECHNICAL_SPECIFICATION.md — previously consolidated specification.
7. docs/GAAC_PIPELINE.md — first source connector.
8. docs/AI_EXTRACTION_FRAMEWORK.md — extraction and classification rules.
9. docs/ARCHITECTURE.md, docs/DATA_MODEL.md, docs/REQUIREMENTS.md, docs/ROADMAP.md.
10. schemas/analysis-output.schema.json and database/migrations/001_initial_schema.sql.

If documents conflict, do not guess. Record the conflict, recommend a resolution and preserve core product invariants. This handover and Product Blueprint govern product behavior; schema and migration are implementation drafts that must be technically validated.

## 3. Current repository state
The repository currently has product/technical documentation, a JSON Schema draft for AI analysis output, an initial PostgreSQL SQL migration draft and a GAAC pipeline specification.

Do not assume it contains a functioning production application, configured YouTube credentials, verified XP channel ID, working transcript access, deployed database, cloud infrastructure, authentication or live AI integration. Inspect the tree and report the actual state.

The SQL migration has not been certified by execution against PostgreSQL. The JSON Schema has been parsed as JSON, but must receive full schema validation and positive/negative fixtures. Reconcile both with ORM models and business rules.

## 4. Product outcome
The system collects selected institutional market material and turns it into traceable intelligence: source-level views; macroeconomic outlook; global asset allocation by class/subclass only when evidenced; direction, conviction and horizon; risks, opportunities, scenarios and indicators; evidence, attribution and epistemic type; institutional comparison and historical changes; review/approval; monthly consolidated outlook.

It supports the International Investment Committee. It does not make allocation decisions or execute investments.

## 5. Non-negotiable controls
1. Evidence for every material claim.
2. Original content and raw model output preserved.
3. Immutable analysis runs and historical snapshots.
4. Human approval before official publication.
5. No unsupported probability, conviction, horizon or subclass.
6. No fabricated transcription, quote, source, participant or market fact.
7. Absence of mention is not neutrality.
8. Extraction confidence is not institutional conviction.
9. No simple average masquerading as consensus.
10. Internal thesis is separate and later.
11. Backend role-based access and audit.
12. Only licensed/permitted source content may be stored or processed.

## 6. First assignment — assessment, not a giant build
Before substantial implementation, return a concise engineering assessment containing:
- actual repository tree and existing executable code;
- current framework/dependencies if any;
- existing migrations and their execution status;
- schema/SQL inconsistencies;
- missing environment/configuration;
- recommended initial project structure;
- first sprint plan;
- blockers requiring product-owner decisions.

Do not ask the product owner to repeat decisions already documented. Ask only if a genuinely blocking external choice cannot be resolved safely (credentials, verified channel identity, hosting account or source rights).

## 7. First implementation target
Build a thin but real vertical slice:

Administrator configures XP GAAC source → manual sync → video candidates discovered → GAAC relevance classified → content metadata stored idempotently → transcript status/segments stored → mock or configured AI analysis → JSON Schema/business validation → evidence-linked analysis persisted → Reviewer approves/rejects/requests changes → approved content appears in a minimal dashboard/list.

A mock AI provider and fixture transcript are acceptable for automated tests. Live YouTube and AI integrations must be configured separately and must not be falsely reported as working.

## 8. Implementation sequence
Follow docs/DELIVERY_BACKLOG.md:
- Phase 0: repository and technical foundation.
- Phase 1: source registry and GAAC discovery.
- Phase 2: transcript and evidence.
- Phase 3: AI Intelligence Engine.
- Phase 4: review and access control.
- Phase 5: initial UI.
- Phase 6: historical comparison.
- Phase 7: macro data.
- Phase 8: monthly report and PDF.
- Phase 9: expansion and hardening.
- Phase 10: internal macro thesis (future).

Do not jump to advanced dashboard visuals before the evidence-backed workflow works.

## 9. Required engineering deliverables
Runnable local development environment; database migration chain from empty database; API and domain services; background workers and scheduler; YouTube connector behind an adapter; transcript adapter and explicit unavailable state; AI provider abstraction and deterministic mock; JSON Schema and business validation; review workflow and RBAC; minimal web interface; automated tests and CI; .env.example, setup instructions and operations notes; docs/IMPLEMENTATION_STATUS.md updated every phase.

## 10. Reporting protocol
At the end of each phase, report implemented scope, files/modules changed, commands run, tests passed/failed, migration status, manual setup still required, known limitations, acceptance criteria met/not met and recommended next phase.

Do not claim complete based only on generated files. Evidence means tests executed, services started, migration applied or API calls verified in the actual environment.

## 11. Product-owner decision protocol
Ordinary implementation choices consistent with documented architecture may be made by the engineering agent. Material changes to user roles, approval gates, taxonomy, data semantics, source scope, consensus methodology, retention/licensing or product scope require a concise decision request with options and consequences before committing.

## 12. First response expected from Claude Code
After reading docs and inspecting the repo, respond with:
1. Repository assessment.
2. Architecture recommendation.
3. Conflicts/risks found.
4. First sprint plan.
5. Exact commands to run.
6. What you need from the product owner, if anything.

Then begin Phase 0 and Phase 1 in bounded, testable increments.
