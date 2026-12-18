# Graph Report - PSE_Tool  (2026-10-06)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 463 nodes · 1446 edges · 19 communities (9 shown, 10 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 21 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `90249eaf`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- app.js
- server.py
- PSEService
- service.py
- DomainTests
- WorkflowTests
- Proposed PennDOT estimating engine
- RulesTests
- db.py
- export-xlsx.mjs
- evaluate_item
- ServerTests
- manifest.json
- Proposed structural quantity cross-verification
- Proposed Contingency and Inflation module
- pse-companion

## God Nodes (most connected - your core abstractions)
1. `PSEService` - 65 edges
2. `WorkflowTests` - 46 edges
3. `h()` - 41 edges
4. `Validation` - 27 edges
5. `text()` - 26 edges
6. `make_server()` - 24 edges
7. `openItemForm()` - 22 edges
8. `openImportPreview()` - 21 edges
9. `RulesTests` - 20 edges
10. `button()` - 20 edges

## Surprising Connections (you probably didn't know these)
- `ServerTests` --uses--> `PSEService`  [INFERRED]
  tests/test_server.py → pse/service.py
- `WorkflowTests` --uses--> `Conflict`  [INFERRED]
  tests/test_workflow.py → pse/service.py
- `WorkflowTests` --uses--> `Forbidden`  [INFERRED]
  tests/test_workflow.py → pse/service.py
- `WorkflowTests` --uses--> `PSEService`  [INFERRED]
  tests/test_workflow.py → pse/service.py
- `WorkflowTests` --uses--> `Validation`  [INFERRED]
  tests/test_workflow.py → pse/service.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Proposed estimating-engine resource pillars** — additional_resources_estimating_engine, additional_resources_ecms, additional_resources_autotab, additional_resources_publication_408 [EXTRACTED 1.00]

## Communities (19 total, 10 thin omitted)

### Community 0 - "app.js"
Cohesion: 0.12
Nodes (85): activeQuantities(), api(), app, badge(), button(), date(), dialog, empty() (+77 more)

### Community 1 - "server.py"
Cohesion: 0.07
Nodes (26): build_package(), _specifications(), _summary(), _workbook(), seed_service(), make_server(), do_GET(), do_PATCH() (+18 more)

### Community 2 - "PSEService"
Cohesion: 0.13
Nodes (9): _clean(), Conflict, _hash(), _id(), _json(), _now(), PSEService, _required() (+1 more)

### Community 3 - "service.py"
Cohesion: 0.09
Nodes (24): calculate_allowance(), calculate_fixed_allowance(), calculate_quantity(), length_unit(), required(), calculate_scenario(), decimal_string(), decimal_value() (+16 more)

### Community 4 - "DomainTests"
Cohesion: 0.10
Nodes (4): APITestCase, DomainTests, ImportTests, PricingTests

### Community 6 - "Proposed PennDOT estimating engine"
Cohesion: 0.09
Nodes (21): Project Database Program (AutoTAB), BC-700M (Pub 219M, Standards for Bridge Construction), BD-621M (stated Pub 218M, Ground Mounted Signs), Bulletin 15 (Pub 35, Approved Construction Materials), Publication 408 Change Packets and Effective Dates, Component Item Schedule (CIS), Design Manual Part 3 (Pub 14M, Plans Presentation), PennDOT Digital Delivery Technical Resources and Workspace (+13 more)

### Community 9 - "export-xlsx.mjs"
Cohesion: 0.21
Nodes (9): costs, estimate, excelNumber(), [input, output], literal(), release, sheets, workbook (+1 more)

### Community 10 - "evaluate_item"
Cohesion: 0.35
Nodes (7): evaluate_item(), _finding(), _matches(), _regex(), _relationship(), _reviewed_proprietary(), _tags()

### Community 12 - "manifest.json"
Cohesion: 0.40
Nodes (4): excluded, existing_reference_files, files, source_access

## Knowledge Gaps
- **23 isolated node(s):** `app`, `dialog`, `names`, `paths`, `state` (+18 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 87 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **10 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PSEService` connect `PSEService` to `db.py`, `service.py`?**
  _High betweenness centrality (0.006) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `WorkflowTests` (e.g. with `Conflict` and `Forbidden`) actually correct?**
  _`WorkflowTests` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `app`, `dialog`, `names` to the rest of the system?**
  _23 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `app.js` be split into smaller, more focused modules?**
  _Cohesion score 0.1198501872659176 - nodes in this community are weakly interconnected._
- **Should `server.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06993006993006994 - nodes in this community are weakly interconnected._
- **Should `PSEService` be split into smaller, more focused modules?**
  _Cohesion score 0.1344632768361582 - nodes in this community are weakly interconnected._
- **Should `service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09049773755656108 - nodes in this community are weakly interconnected._