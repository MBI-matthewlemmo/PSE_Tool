# Pavement station workflow delivery status

2026-10-08 — Approved pavement-only station-section workflow implemented as a new formula/manual review workbook. The native desktop control installation remains incomplete.

## Files

- Review workbook: `workbooks/quantity-standard/PSE-Pavement-Sections.xlsx`
- Usage and limits: `workbooks/quantity-standard/Pavement-Sections-Review.md`
- Shared authoring generator: `workbooks/quantity-standard/support/build-station-workbook.mjs`
- Native-preservation finalizer: `workbooks/quantity-standard/support/finalize-station-workbook.py`
- Reference calculation model/tests: `station-model.mjs`, `station-model-tests.mjs`
- Actual-manifest formula checks: `verify-station-formulas.mjs`
- Package/preservation checks: `test-station-workbook.py`
- Readable proposed desktop code: `support/PavementSections.bas`, `support/Build-Pavement-Sections-Desktop.ps1`
- Independent review: `docs/pavement-station-workflow-review.md`

## Completed

Quantity Sections provides ten stable station definitions. Pavement Markings provides a separate 100-slot editable table per section. All selected marking items propagate through formulas. Stable calculation IDs link measurements, proof blocks, estimate quantities and captures. Station span is independent of measured length; markings width is entered in inches. Incomplete inputs, wrong units, overlap, orphaned item assignments and invalid scope block quantities. Retirement retains inputs and proof. Measurement signatures include station limits, source/evidence, formula text and individually encoded proof notes/revision.

The original three selections, two demonstration sections, four migrated PM-S calculation IDs, measurement data, reordered tab layout, earlier history and images are retained. The six other discipline sheets are ordinarily hidden; their formulas and native worksheet parts remain intact. Read Me and Instructions are updated. Original source workbook bytes are unchanged.

Verification: 19 independent model tests, 26 formula fixture checks, 5 package checks and 9 non-native packaging safety checks pass. Formula tests disclose a FORMULATEXT text fixture and unsupported array cases. Independent package review found no formula/manifest mismatches, duplicate table IDs or broken internal relationships. All original proof cells and images were preserved. Detailed evidence and limits are in the review report.

## Remaining

Native Excel COM creation failed (`0x80080005`). Automatic approval review could not execute an outside-sandbox attempt because its service returned HTTP 404 for an unavailable API deployment. The original VBA is retained in the staging candidate, but new section/item actions and baseline updates are not installed or compiled. Do not describe `support/pavement-macro-candidate.xlsm` as a finished desktop version. No security settings were changed and no alternate approval route was used.

When native automation is available, use the prepared script to create a separate desktop output and run `native-station-tests.ps1 -Native` on its disposable test output. Verify desktop buttons/events, actual Excel sorting, FORMULATEXT change detection, multi-review acceptance/metadata and incomplete-peer overlap handling. Inspect native print pagination. Actual Excel for the web testing also remains pending; no connected editable workbook was available.

All generated files remain within PSE_Tool. The website, live ORD/ECMS integrations, AutoTAB exports, and network resources are unchanged.
