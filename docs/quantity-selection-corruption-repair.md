# Workflow workbook packaging repair — October 8, 2026

The user reported that Excel could neither open nor repair the October 7 workflow workbook. That native rejection supersedes the prior static/preview PASS. The comparison workbook remains unchanged.

## Latest status: table repair

Excel opened the first repair far enough to recover the workbook, but the user supplied a recovery log removing tables 5, 10, 12 and 14, repairing tables 13 and 15, and removing table records from table 21. The first repair was therefore insufficient for native compatibility.

The finalizer incorrectly assigned a table's global ID from its package filename. In the user-reorganized source workbook these numbers differ. Six duplicate ID groups exactly match the six existing tables named by Excel's recovery log. The second repair restores all existing IDs by table name and allocates new IDs independently; all 21 IDs are unique. The finalizer now refuses to publish duplicate IDs.

Quantity Sections also contained three incorrect calculated-column defaults: Quantity and Review State referred to the first discipline for every row; Open Workup pointed to the first proof block for every row. Those defaults were removed while retaining all explicit worksheet formulas. Its five uniform lookup/check columns retain their defaults. This corrects a confirmed metadata inconsistency; the exact reason Excel removed table 21 records is not established until native reopening. The catalog search default was also aligned with its existing worksheet formula so the default and current cells use the same table-relative row calculation.

Current delivered SHA-256: `e2fbfd2d2ad4b210fa43b2f46fac73cca9cca633162ec73631d94f11d2d64b4c` (1,336,719 bytes).

First repair preserved at `workbooks/quantity-standard/support/debug/pre-table-repair-20261008.xlsx`. The second repair changes **13 table XML parts only**. Every non-table part is byte-identical to that backup, including all worksheet measurements, formulas/caches, links, layout, images and history. Source SHA-256 remains `08170e704a069a87b9946d80801feca8959488fea2f507ccfd4be90b749449ba`.

Fresh verification on the delivered file: four table regressions pass after failing on the previous file; two package-order tests and seven feature tests pass; SDK metadata audit has no findings. An independent reviewer confirmed the exact allowed metadata edits and preservation. Native reopening remains pending. The recovery XML is evidence against the first repair, not a successful test of this second repair.

Evidence: `support/table-metadata-repair.json`, `support/test-workbook-table-integrity.py`, and [independent table repair review](quantity-selection-table-repair-review.md).

## Diagnosis

Rejected workflow SHA-256: `47bb5aeec24b8776e122a3c2fa0d3d02fd8dfc86e747a5a2698c7e20a78cf483`.

The packaging finalizer sorted workbook children using only the core SpreadsheetML names. Unknown Office compatibility and revision nodes received rank 999. This moved `mc:AlternateContent` and `xr:revisionPtr` from their original positions after `workbookPr` to positions after `extLst`. The compatibility Choice contains the Office absolute-path element, which belongs before workbook protection/views in the workbook sequence.

A read-only audit against the Open XML SDK workbook particle identified one order violation in the rejected workflow and none in the original comparison. Previous tests checked declared namespaces and the order of core children but did not account for the effective position of AlternateContent. Two regression tests failed before repair: exact original root ordering, and SDK attribute/child-order audit.

Schema reference: Open XML SDK `data/schemas/schemas_openxmlformats_org_spreadsheetml_2006_main.json`, repository commit `431ab05cf160248cc3885a4a766026d4f8243792`, retrieved read-only via GitHub. A reduced schema metadata copy is saved with the support audit.

## Repair and preservation

The finalizer now retains the source's complete root sequence and refuses to guess where an unknown new root child belongs. The delivered package was repaired by reordering only the existing children of `xl/workbook.xml`. Namespace declarations, node contents and attributes remain intact.

Rejected file preserved at `workbooks/quantity-standard/support/debug/rejected-workflow-20261008.xlsx`.

Repaired workflow SHA-256: `39ae6ce14719d9ba9de17f22e5d29d7f21adf73b1b9774172e9682d03e37a948`.

Comparison SHA-256, unchanged: `08170e704a069a87b9946d80801feca8959488fea2f507ccfd4be90b749449ba`.

ZIP comparison confirms that **only `xl/workbook.xml` changed**. All worksheet cells/formulas/caches, styles, tables, drawings, images, evidence, review and baseline records are byte-for-byte unchanged. The unordered root child content/attributes are identical before and after. No workbook data recalculation or broad artifact re-export was appropriate for this packaging-only repair; existing render dependencies are unchanged.

## Fresh verification

- `support/test-workbook-package-order.py`: two tests pass after previously failing.
- `support/selection-feature-tests.py`: seven tests pass.
- SDK metadata attribute/child-sequence audit: no findings on the repaired package.
- Original data/layout/quantity verification remains applicable because the repair changes no content parts.

The corrected path is `workbooks/quantity-standard/PSE-Quantity-Workflow.xlsx`; no alternate user-facing workbook was created.

## Native limitation

Computer Use initialized, but its first Excel inventory request did not execute: automatic approval review failed with HTTP 404 because the API deployment was unavailable. The route was not retried or bypassed. No Office security settings were changed. The schema defect is corrected; successful native opening remains pending the user's reopen confirmation. The screenshot established rejection before repair, not the outcome after repair.
