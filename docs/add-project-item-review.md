# Independent Add to Project review — October 8, 2026

**Specification verdict: PARTIAL / NOT YET PASS. Quality verdict: CHANGES REQUIRED.** Three Important runtime-safety findings below. Desktop VBA compilation/button execution and Office Script API execution remain unverified. The supplied XLSX cannot contain a working cloud-script association or VBA button by itself; delivery must identify the controls as prepared, with installation pending.

Reviewed Office Script/planner, VBA, desktop build script, controls authoring/finalizer and twelve planner tests. Inspected candidate `support/add-item-controls-candidate.xlsx` SHA-256 `f3b49bdbd5ae170b4dfbe6cfa79d9ec0072cacb1124f516b0eb5be3bac48d99b` and source backup SHA-256 `e2fbfd2d2ad4b210fa43b2f46fac73cca9cca633162ec73631d94f11d2d64b4c`. No code or workbook was changed by this reviewer; existing passing tests were not rerun.

## Important findings

- **A1 — Existing section references do not prevent reuse of an empty-code item slot.** Office Script `Add-Project-Item.office-script.ts:25` and VBA `AddProjectItem.bas:64` select an otherwise blank item without requiring its Selection ID to be unreferenced by tblSections. Clearing an old item code/discipline while leaving section assignments can cause a subsequent add to bind those old calculations to the new catalog item. Require zero existing section references before selecting an unused item slot.
- **A2 — Empty assignment fields do not establish an unused calculation.** Office Script line 31 and VBA line 75 check only assignment/station fields. Neither checks linked schedule measurement/evidence/manual-basis inputs or workup notes/revision. A pre-entered or orphan measurement can therefore be attached to the new item. Read the linked inputs and permit only genuinely pristine slots, accounting for known initial defaults such as Input Units and Basis Confirmed=No. Preserve user-entered zeros as occupied measurements.
- **A3 — Office Script rollback can stop before restoring successful writes.** At lines 103/114, put records a cell before setValue, then rollback restores in reverse without independent error handling. If writing the section Selection ID fails because it is protected, rollback retries that same protected cell and throws before restoring the already-written item code/discipline. Record only successful writes and/or attempt each restoration independently; report any incomplete rollback explicitly. VBA's On Error Resume Next rollback does not have this exact abort path.

## Other findings and scope

The typed planner separates selection from writes and preserves exact item codes. It rejects duplicate catalog/project keys, dirty selection fields and station zero values; prerequisites check estimate, schedule, capture and proof identity. Performed lookups use stable IDs and current table row positions. The confirmation's measurement hyperlink uses MATCH at formula evaluation time, so table sorting does not freeze the schedule destination. Proof blocks are fixed and the saved proof location remains tied to the selected Calc ID.

The twelve tests exercise the pure planner, not actual worksheet APIs, VBA syntax/compilation or rollback. Add coverage for A1–A3 before claiming safe insertion. Existing-item navigation tolerates some incomplete connections; its status should not imply those connections were fully validated.

The controls candidate has non-overlapping added column-width definitions, unique new conditional-format priorities and conventional discipline list validation. Its macro-free cells labelled Add to Project are not executable buttons until installation. The desktop builder requires the verified input hash, preserves an existing desktop output, imports the readable module through Excel, creates actual form controls, saves format 52 and checks for vbaProject.bin. It does not fabricate an XLSM or change Trust Center settings. VBA compilation and button behavior still require a permitted native test; a saved VBA binary alone would not prove either.

Office Script must be associated through the user's Excel web account/Automate availability. Desktop COM startup failed with 80080005; Computer Use inventory did not execute because approval review returned HTTP 404. These are real delivery limits. Do not present either automation as installed or tested. Provide the readable scripts, the verified controls workbook, concise installation steps and the manual alternative while stating which runtime steps remain pending.

## Fix re-review and delivery verdict

**Source/package quality verdict: PASS for the prepared-slot feature, with native execution still pending. User-facing implementation status: PARTIAL until desktop/web installation and an actual click test.** A1–A3 are addressed; no unresolved Important or Critical source finding identified in this re-review. This supersedes the open findings above, not the runtime limitations.

| Finding | Re-review |
|---|---|
| A1 referenced item-slot reuse | ADDRESSED. Office planner excludes any Selection ID used by a section; VBA uses ItemHasSections before reserving the item. |
| A2 existing measurement/proof reuse | ADDRESSED for prepared slots. Both implementations require blank governing measurement, manual-basis, provenance/evidence inputs and Basis Confirmed=No; genuine zero is occupied. Notes/revision, screenshot cells and intersecting proof shapes also block reuse. Known initial formula/default fields are intentionally retained. |
| A3 Office rollback abort | ADDRESSED. Only successful writes enter the journal; each rollback write, format restore and recalculation is attempted independently. Incomplete restoration is explicitly reported. |

Reviewed the sixteen planner cases and five new tests that run the production Office Script main against an explicit in-memory Excel boundary. The boundary tests cover successful insertion, duplicate navigation, a protected third write, dirty proof notes, zero measurements and recalculation failure with restoration. The root reports all passing; these are meaningful adapter tests but not evidence of actual ExcelScript API execution or VBA compilation. Existing passing tests were not rerun here.

An independent package comparison confirms the candidate hash remains `f3b49bdbd5ae170b4dfbe6cfa79d9ec0072cacb1124f516b0eb5be3bac48d99b`, with identical part inventory to backup `e2fbfd2d2ad4b210fa43b2f46fac73cca9cca633162ec73631d94f11d2d64b4c`. Only Instructions, Read Me, Item Search and styles differ. All other package parts, including prior calculation worksheets and table metadata, are byte-identical. The change receipt identifies the intended guide cells and 29 controls cells.

No new concrete blocking API/null/reference defect was identified by source review. The production Office Script uses table bodies, header names and IDs; schedule navigation recomputes row positions with MATCH. Actual script compilation/API execution, VBA compilation, form-control execution and Office policy compatibility remain unverified.

Minor extension note: the Office Script proof scan currently recognizes Calc IDs matching `^[A-Z]{2}-S\d+$`; all prepared IDs match. If later capacity uses arbitrary IDs, derive proof candidates from the section/discipline registry or require this pattern in extension guidance. VBA locates proof IDs without that pattern restriction.

Deliver the controls workbook and readable VBA/Office Script/build files as prepared components, with the manual fallback. Do not label the current XLSX's cell labels as installed executable buttons. The desktop XLSM has not been built, and the web script still needs account association/Automate availability. No fabricated macro package, native bypass or security-setting change is part of this review.
