# Independent table-repair review — October 8, 2026

## Initial diagnosis review

**Specification/quality status: repair pending. Native Excel opening remains unverified.** The second user-reported recovery supersedes any prior claim that the root-order repair alone established usability.

Read-only inspection independently confirms six duplicate global table-ID groups in the current workflow. The original table ID is not reliably the numeric suffix of its part filename. Preserving original name-to-ID identity and allocating new IDs independently above the original maximum is the correct repair direction. The duplicate groups correspond to the affected existing table parts reported by Excel. These are concrete package constraints missed by the previous local-schema and part-relationship checks.

For `xl/tables/table21.xml` (`tblSections`), independent comparison with every saved worksheet formula confirms:

| Column | Distinct explicit row formulas | Existing calculated-column metadata |
|---|---:|---|
| Quantity | 7 | First discipline (markings) only |
| Review State | 7 | First discipline (markings) only |
| Open Workup | 140 | First proof block only |
| Item Code, Description, UOM, Assignment, Section Check | 1 each | Matches the homogeneous row formulas |

Removing calculatedColumnFormula from only the three heterogeneous columns is justified: the default metadata does not describe the row-specific keyed calculations/navigation and could overwrite them during table editing or propagation. Keeping explicit worksheet formulas and the five homogeneous metadata formulas preserves intended behavior. **This conflict alone does not establish why Excel removed records from table21.** Excel can represent exceptions within calculated columns; recovery-message attribution remains uncertain until native reopening succeeds or more specific diagnostic evidence identifies an invalid record.

Additional independent checks found all 21 table relationships resolved to their parts and all table column names matched the corresponding saved worksheet header cells. No further concrete table21 compatibility defect was identified in these checks. They are not full Excel validation.

This review changed no workbook, source, code or security setting. Awaiting the exact repaired package, preservation receipt and regression evidence before a repair verdict.

## Candidate repair review

**Repair specification verdict: PASS. Repair quality verdict: PASS for the identified table-ID and formula-metadata defects. Native Excel usability: PENDING.** No Critical or Important defect identified in this targeted repair. This is not a clean-opening certification and does not establish table21's exact recovery cause.

Independently inspected candidate `workbooks/quantity-standard/support/table-repair-candidate.xlsx`, SHA-256 `e2fbfd2d2ad4b210fa43b2f46fac73cca9cca633162ec73631d94f11d2d64b4c`, against backup `support/debug/pre-table-repair-20261008.xlsx`, SHA-256 `39ae6ce14719d9ba9de17f22e5d29d7f21adf73b1b9774172e9682d03e37a948`.

- Package inventories are identical. Exactly 13 table parts changed; **all non-table parts are byte-identical**, including workbook ordering, worksheet formulas/caches, styles, relationships, images and historical/evidence content.
- All 21 table IDs are unique. Each existing table retains the original comparison's ID by name; new tables use independently allocated IDs. The original comparison still hashes to `08170e704a069a87b9946d80801feca8959488fea2f507ccfd4be90b749449ba`.
- An independent XML comparison normalized only the authorized ID changes, removed the three heterogeneous tblSections calculatedColumnFormula defaults, and aligned the catalog Search Match template with its already-correct cell formula. After those exact operations, old/new table XML matched. No unexpected metadata edit was found.
- The catalog template now uses `ROW()-ROW(tblCatalog[#Headers])`, consistent with saved cells and resilient to movement of the table header. Explicit per-record section quantities, reviews and proof hyperlinks remain untouched.

The finalizer now keeps separate name-to-part and name-to-ID maps, allocates new IDs from the maximum original ID, omits only the three heterogeneous section defaults, aligns the catalog template, and refuses publication if any final global table ID is duplicated. These changes directly address recurrence.

Reviewed the four new regression tests: uniqueness, original identity preservation, selective heterogeneous-default removal, and row-by-row translated formula-template agreement. The last uses read-only formula translation rather than rewriting the workbook. The root reports all four failed before repair and passed for the candidate, with zero SDK audit findings. Existing passing tests were not rerun by this reviewer.

The candidate is suitable for the next native reopen check. Until Excel opens it without recovery, report the confirmed structural corrections and preserved contents rather than claiming the workbook is fully fixed. Automatic native inspection remains unavailable; no bypass or security change was attempted.
