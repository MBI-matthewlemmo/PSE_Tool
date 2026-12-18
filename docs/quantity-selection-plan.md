# Quantity item-selection workflow Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement task-by-task.

**Goal:** Deliver a populated macro-free workbook with catalog item selection, stable station-section assignments, linked discipline quantities and per-section proofs.

**Architecture:** A cleaned, traceable catalog feeds Item Selection. Quantity Sections assigns stable calculation IDs to selected items and locations; schedules and proofs look up that assignment by ID. Existing formulas/history and the user's Instructions/Read Me remain in the comparison source; the revised copy integrates the new workflow and updates guide entries.

**Tech Stack:** Bundled Python for read-only CSV/OOXML analysis, bundled Node @oai/artifact-tool for authoring, supplementary OOXML preservation/finalization where tool coverage is missing.

**Spec:** docs/quantity-selection-design.md

## Global Constraints

- Save all files inside PSE_Tool; preserve the user-reorganized original as a comparison copy.
- Read original resources without writing; preserve item codes/prefixes/suffixes as text.
- Stable calculation IDs bind input, section assignment, evidence, review and proof.
- Unit and payment choices require engineering confirmation; no universal PennDOT rounding.
- Browser ordinary formulas and hyperlinks are the usable output; actual browser/native verification limitations remain explicit.

## Task 1: Traceable catalog

**Files:** support/selection-catalog.py, selection-catalog-tests.py, item-catalog.json, catalog-quality.json under workbooks/quantity-standard.
**Consumes:** Old/ECMS_Complete_Master_Items.csv, Old/ECMS_0201_Items.csv, Old/ECMS_Prefix_Knowledge_Base.csv.
**Produces:** JSON records {prefix,suffix,code,description,uom,status,discipline,prefixDescription,source,sourceRow,verification}, with deterministic exact-code uniqueness and rejected rows report.

- [ ] Write failing assertions for 0930-0004 SF, 0930-0101 LB, 0930-0110 EA, 0960-0002 LF, preserved leading zeroes and invalid/navigation row rejection.
- [ ] Run those assertions before implementing the parser.
- [ ] Recognize normal and known shifted schemas explicitly. Map units with a documented exact dictionary; keep unknown units as unknown for review. Classify disciplines conservatively and retain an editable project discipline choice.
- [ ] Execute tests and record accepted/rejected/duplicate counts, input hashes and coverage.

## Task 2: Workbook workflow

**Files:** support/build-selection-workflow.mjs, selection-contract.json, PSE-Quantity-Workflow.xlsx, support/selection-verification files.
**Consumes:** Task 1 catalog JSON and the current PSE-Quantity-Browser.xlsx, preserving user tab order and guide content.
**Produces:** Item Catalog/Search, Item Selection, Quantity Sections, linked Project & Estimate and discipline schedules, per-record workup links and proof spaces.

- [ ] Write meaningful failing checks for selected exact-code metadata, discipline-only changes, two DY/4 station sections, stable-ID lookup after sort, blank vs zero, item aggregate and evidence association.
- [ ] Author with artifact-tool. Use literal keyed assignment records, not row-dependent IDs. Clearly label any prepared capacity and show how to extend it.
- [ ] Populate demonstration item lookup and sections 100+00–250+00 / 250+00–500+00, two-stripe quantities and distinct proof links.
- [ ] Integrate item register formulas and capture/review signatures. Every changed input or station limit must require recheck even when quantity is unchanged.
- [ ] Recalculate/inspect. Preserve native formulas and caches transparently when unsupported engine functions require equivalent verification.
- [ ] Render changed views, inspect saved XML/native table metadata and record results.

## Task 3: Review and delivery

**Files:** docs/quantity-selection-review.md, docs/quantity-selection-progress.md, workbook README/instructions.
**Consumes:** Final output, source-preservation hash evidence, tests and previews.
**Produces:** Independent spec/quality review, resolved substantive defects, verified output and concise usage instructions.

- [ ] Independently verify item lookup, two sections, item totals, stable IDs, source/evidence linkage, screenshot spaces, blank inputs, inactive rows, unit mismatches and baseline/history preservation.
- [ ] Fix confirmed defects and rerun affected checks.
- [ ] Report actual browser and desktop verification status; do not claim macros or Excel web tested without execution.
- [ ] Deliver the revised workbook with the shortest practical first-use path.
