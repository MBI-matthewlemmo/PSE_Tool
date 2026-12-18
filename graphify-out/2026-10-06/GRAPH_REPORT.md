# Graph Report - PSE_Tool  (2026-10-06)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 433 nodes · 1336 edges · 17 communities (10 shown, 7 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 25 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `90249eaf`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- app.js
- service.py
- PSEService
- decimal_value
- DomainTests
- Proposed PennDOT estimating engine
- WorkflowTests
- make_server
- RulesTests
- evaluate_item
- export-xlsx.mjs
- manifest.json
- Proposed structural quantity cross-verification
- Proposed Contingency and Inflation module
- pse-companion

## God Nodes (most connected - your core abstractions)
1. `PSEService` - 63 edges
2. `h()` - 41 edges
3. `WorkflowTests` - 32 edges
4. `Validation` - 26 edges
5. `text()` - 26 edges
6. `openItemForm()` - 22 edges
7. `make_server()` - 22 edges
8. `RulesTests` - 20 edges
9. `overviewPage()` - 20 edges
10. `reviewPage()` - 20 edges

## Surprising Connections (you probably didn't know these)
- `WorkflowTests` --uses--> `Conflict`  [INFERRED]
  tests/test_workflow.py → pse/service.py
- `WorkflowTests` --uses--> `Forbidden`  [INFERRED]
  tests/test_workflow.py → pse/service.py
- `WorkflowTests` --uses--> `PSEService`  [INFERRED]
  tests/test_workflow.py → pse/service.py
- `WorkflowTests` --uses--> `Validation`  [INFERRED]
  tests/test_workflow.py → pse/service.py
- `ServerTests` --uses--> `PSEService`  [INFERRED]
  tests/test_server.py → pse/service.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Proposed estimating-engine resource pillars** — additional_resources_estimating_engine, additional_resources_ecms, additional_resources_autotab, additional_resources_publication_408 [EXTRACTED 1.00]

## Communities (17 total, 7 thin omitted)

### Community 0 - "app.js"
Cohesion: 0.13
Nodes (80): activeQuantities(), api(), app, badge(), button(), date(), dialog, empty() (+72 more)

### Community 1 - "service.py"
Cohesion: 0.06
Nodes (9): Connection, Database, build_package(), _specifications(), _summary(), _workbook(), seed_service(), main() (+1 more)

### Community 2 - "PSEService"
Cohesion: 0.13
Nodes (11): _clean(), Conflict, Forbidden, _hash(), _id(), _json(), _money(), _now() (+3 more)

### Community 3 - "decimal_value"
Cohesion: 0.09
Nodes (23): calculate_allowance(), calculate_fixed_allowance(), calculate_quantity(), length_unit(), required(), calculate_scenario(), decimal_string(), decimal_value() (+15 more)

### Community 4 - "DomainTests"
Cohesion: 0.10
Nodes (4): APITestCase, DomainTests, ImportTests, PricingTests

### Community 5 - "Proposed PennDOT estimating engine"
Cohesion: 0.09
Nodes (21): Project Database Program (AutoTAB), BC-700M (Pub 219M, Standards for Bridge Construction), BD-621M (stated Pub 218M, Ground Mounted Signs), Bulletin 15 (Pub 35, Approved Construction Materials), Publication 408 Change Packets and Effective Dates, Component Item Schedule (CIS), Design Manual Part 3 (Pub 14M, Plans Presentation), PennDOT Digital Delivery Technical Resources and Workspace (+13 more)

### Community 7 - "make_server"
Cohesion: 0.15
Nodes (15): make_server(), do_GET(), do_PATCH(), do_POST(), _file(), _handle(), _json(), log_message() (+7 more)

### Community 9 - "evaluate_item"
Cohesion: 0.35
Nodes (7): evaluate_item(), _finding(), _matches(), _regex(), _relationship(), _reviewed_proprietary(), _tags()

### Community 10 - "export-xlsx.mjs"
Cohesion: 0.22
Nodes (7): estimate, [input, output], literal(), release, sheets, workbook, write()

### Community 11 - "manifest.json"
Cohesion: 0.40
Nodes (4): excluded, existing_reference_files, files, source_access

## Knowledge Gaps
- **24 isolated node(s):** `app`, `dialog`, `names`, `paths`, `state` (+19 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 87 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PSEService` connect `PSEService` to `service.py`, `decimal_value`?**
  _High betweenness centrality (0.006) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `WorkflowTests` (e.g. with `Conflict` and `Forbidden`) actually correct?**
  _`WorkflowTests` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `app`, `dialog`, `names` to the rest of the system?**
  _24 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `app.js` be split into smaller, more focused modules?**
  _Cohesion score 0.1280112044817927 - nodes in this community are weakly interconnected._
- **Should `service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05764145954521417 - nodes in this community are weakly interconnected._
- **Should `PSEService` be split into smaller, more focused modules?**
  _Cohesion score 0.12903225806451613 - nodes in this community are weakly interconnected._
- **Should `decimal_value` be split into smaller, more focused modules?**
  _Cohesion score 0.09435707678075855 - nodes in this community are weakly interconnected._