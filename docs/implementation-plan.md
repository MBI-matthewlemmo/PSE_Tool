# PSE Companion Implementation Plan

**Goal:** Provide a working PennDOT quantity-to-estimate review application, preserving source evidence and independent approvals.

**Architecture:** Python standard-library HTTP service, SQL persistence (SQLite local, optional psycopg PostgreSQL deployment), versioned local evidence storage, browser interface using native modules. Decimal calculations and source-backed deterministic rules control totals and finalization. AI drafting is optional and cannot approve work. Core startup requires no package downloads.

**Constraints:** All new files stay in PSE_Tool. External/network source files remain unchanged. Archived programs are not executed. No automatic PennDOT uploads or policy adoption. No invented official item numbers or compliance clauses. Demo policy rules are visibly identified as engineering/workflow examples.

## Task 1: Domain and pricing
- [x] Test safe formulas, units, fixed and percentage allowances, escalation/index scenarios, bid deduplication/median, custom/proprietary detection and related/incidental decisions.
- [x] Implement `pse/domain.py`, `pse/rules.py`, `pse/pricing.py`, `pse/imports.py` with decimal outputs and explicit missing-input errors.
- [x] Run tests, review behavior and report.

## Task 2: Persistence and workflow API
- [x] Test login/roles, revision conflicts, imported-source preservation, review prerequisites, affected-review invalidation, unresolved findings and immutable/idempotent releases.
- [x] Implement `pse/db.py`, `pse/service.py`, `pse/server.py`, seed examples, source storage and audit events.
- [x] Run end-to-end API tests with disposable databases.

## Task 3: Engineer and reviewer interface
- [x] Build project overview, quantities/calculations, item/specification detail, estimate, recommendations, imports, review queue, sources and release history.
- [x] Show evidence beside work, source revisions, pricing comparables, clear holds and multi-level review actions.
- [ ] Browser exercise blocked by automatic approval-service deployment error; complete workflow exercised through HTTP.

## Task 4: References and deliverables
- [x] Copy selected local examples byte-for-byte under `resources`, with source path, hash and relevance manifest. Already-local Pub 408/ECMS files are referenced without duplicate copies.
- [x] Generate quantity/cost XLSX, specification/justification DOCX, review PDF and evidence manifest in a downloadable ZIP using bundled artifact libraries.
- [x] Inspect generated documents and verify totals/contents.

## Task 5: Verification and handoff
- [x] Run full tests, security/permission checks and obtain independent code review. Browser verification unavailable.
- [x] Refresh Graphify code layer locally; add architecture/resource review documentation.
- [x] Document setup, credentials, deployment, supported import formats and remaining official-source validation needs. Provide running app URL; automatic opening unavailable.

## Implementation decisions
- Existing plan and implementation request constitute approval; do not restart design elicitation.
- Work in the requested root checkout because `.git` writes are sandbox-blocked. No network/remote mutations.
- Use standard-library core dependencies and local SQLite database. PostgreSQL uses the same SQL schema through an optional psycopg adapter via DATABASE_URL.
- Persist exact historical JSON payloads in typed subject revisions, backed by normalized project/item/import/review/source/finding tables.
- Default demonstration users have explicit roles; startup requires local passwords. Never treat a role selector as authorization.
- Every flagged custom item requires reviewed documentation; proprietary matches allow reviewed non-applicability evidence. Unverified suspected requirements remain holds.
- Manual quantity and neutral CSV/XLSX imports are supported; ORD native mappings are configured from actual exports, not assumed.

## Verification limits

See verification.md for evidence and browser/DOCX rendering limitations; shared deployment and native PennDOT integrations remain next-stage work.
