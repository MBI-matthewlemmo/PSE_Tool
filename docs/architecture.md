# Application architecture

The browser interface uses native JavaScript modules, semantic forms and CSS. The same-origin Python HTTP API calls a transactional service; SQLite is the verified storage engine and an optional psycopg adapter uses the same schema. Core startup needs no framework installation.

```mermaid
flowchart LR
  A[Manual measurements] --> C[Versioned quantity evidence]
  B[Retained CSV or XLSX export] --> R[Explicit reconciliation]
  R --> C
  C --> I[Pay item, spec and price basis]
  S[Curated source register] --> I
  I --> F[Scope and applicability decisions]
  F --> Q[Independent quantity, item and discipline review]
  Q --> P[Immutable release snapshot]
  P --> E[XLSX, DOCX, PDF and evidence ZIP]
```

`pse/domain.py` owns Decimal measurements, bounded safe formulas and scenarios. `imports.py` parses neutral records without executing source formulas/macros. `pricing.py` selects exact cohorts and retains duplicate/conflict provenance. `rules.py` evaluates explicit cited engineering/workflow prompts; it does not infer official policy or silently add pay items.

`pse/service.py` validates stored roles, optimistic revision checks, dependencies, documentation and review independence. Each quantity/item/cost edit appends a durable revision. Reviews bind to current revision and dependency fingerprints. Disposition and quantity review changes reopen affected item/discipline acceptance. Source identifiers and import hashes cannot be rewritten by normal quantity edits. Audit events identify the actor and revision.

`pse/server.py` limits files to the workspace, requires same-origin mutation headers and session cookies, rejects cross-origin requests, and serves registered evidence with hash checks. This is a local pilot API, not a hardened shared hosting server.

`pse/exports.py` builds from the stored release snapshot, validates source hashes, includes referenced evidence, verifies ZIP contents and publishes the package atomically. A lock prevents parallel local export races; cached packages must match the exact snapshot. The XLSX exporter uses the bundled artifact library; accepted Decimal amounts remain authoritative when Excel cannot represent them exactly.

No network-drive writing, source macros, archived automation, background monitoring, GitHub publishing, ECMS posting, or ORD model edits are performed.
