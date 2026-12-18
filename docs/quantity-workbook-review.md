# Quantity workbook independent review

**Superseded by the Excel recovery report and repair on 2026-10-07.** Excel removed formula and table records from this reviewed snapshot when the user opened it. The preview assessment below is historical and does not establish native compatibility. See [repair investigation](quantity-workbook-repair.md) and the subsequent repair review. The hash below identifies the rejected snapshot; it no longer matches the current generation receipt.

Final review date: 2026-10-07. The reviewed browser workbook is suitable to share as a populated preview, with the native verification limits below. **No open P1/P2 findings; one nonblocking P3 visual finding.** This is not approval of the full two-workbook plan: the native desktop workbook and native workflow checks remain outstanding.

## Reviewed snapshot

- Workbook: `workbooks/quantity-standard/PSE-Quantity-Browser.xlsx`
- Workbook SHA-256: `fe4636864ef83b87c6e20eb8b04da78b01a1bd944edf1ad5db74a0456d8368ab`
- Contract SHA-256: `6390ce63fda649ba34f9786a9fc1d9e72f0a98b05001cc194e4bbe749d8c173e`
- Builder SHA-256: `3c0fa4799e45fcf9d1adeb83acc7d87818e98e81932d8f5645adf3b320b7dd4d`

These hashes match the final `support/generation-receipt.json`. Any workbook/source change requires affected checks and a new receipt.

## Evidence and scope

Reviewed the approved plan, builder, model/tests, contract, evaluation/finalization scripts, VBA module, native build/verifier scripts, and desktop README. Independently inspected the final XLSX package and opened it read-only with openpyxl. Reviewed the affected Project, MPT, Detailed Workups, and Read Me render layouts. No production files, workbook contents, Git state, macros, or Excel sessions were changed by this reviewer; only this report was written.

Verified:

- The saved front sheet contains current estimate **$67,499**, selected baseline **$67,587**, and delta **-$88**.
- The workbook retains ordinary structured worksheet formulas. The inspected package contains 1,485 formula cells and zero cached error cells.
- Baselines, Reviews, and Change Log contain **zero executable formulas**. Baseline formula evidence is a true text value retaining the leading `=`.
- Every explicitly named structured table/column reference inspected resolves. Table schemas and calculated-column definitions are present. Header rows and the first two ID columns are frozen on the inspected schedules.
- Worksheet/workbook child-element ordering follows the applicable OOXML sequence. Workup print definitions include three intended regions, with manual breaks before rows 39 and 56; this establishes definitions, not actual pagination.
- Independently compared **972 fields** across all 18 calculation capture rows and 15 item capture rows, joined by stable source table/Calc ID or Pay Item. There are **zero mismatches**. The comparison normalizes only absent/empty values and deliberately preserves the distinction between numeric zero and blank.
- MPT peak/sum/device-day components have zero bid extensions and remain attached to the parent LS. Their support amounts are $288, $750, and $158.40. The parent LS alone extends at $7,500.
- Re-ran the independent quantity/model assertions and the five desktop static syntax/contract/path checks; all passed. The final equivalent-formula engine evidence records **17 passing checks**. Its structured-reference, FORMULATEXT, and array handling transformations are verification adaptations, not native Excel execution.

## Resolved substantive findings

1. **Frozen formula evidence executed as formulas.** The earlier export had 17 executable baseline Formula cells. Final exported history has none, and evidence remains literal text.
2. **Empty source fields became zeros in capture.** The native lookup now uses `ISBLANK(INDEX(...))` to preserve genuinely empty cells.
3. **Explicit zeros became blanks in evaluated capture caches.** The penultimate export had 197 such mismatches. The final lookup/evaluation fix and independent full-field comparison establish zero mismatches in the reviewed file.
4. **Invalid source assignment/scope could silently reduce the headline total.** The total now gates on all source Validation states. Invalid baseline selection is also explicit on the front sheet, with an unavailable comparison delta.
5. **Arbitrary rounding-method text silently selected Up.** Item validation now checks allowed rounding methods.
6. **Previously retired scope showed a repeated removal delta.** Historical effective quantity now considers baseline Scope, and change classification compares the frozen signature and scope.
7. **Review matching was case-insensitive or accepted incomplete reviewer/date records.** Review and historical signature comparisons now use EXACT. Acceptance and displayed checker lookup use aligned qualifying criteria.
8. **New source rows could lose workup/checker formulas.** The contract and VBA calculated-column list now include those fields. The module copies formulas and refreshes the source print area after adding a row.
9. **Irregular workup measurements were outside the printed proof.** The intended workup print area now includes geometry and MPT proof regions. Sketch labels use variables rather than stale hardcoded measurement values; the live workup output identifies RD-004 and 150 SY.
10. **Browser instructions conflicted with complete capture or hid the required signature.** The workflow now directs users to the visible Current Capture signature and explains unhide navigation. Baseline instructions require complete unfiltered capture rows.
11. **Native verifier forced macros off, and VBA recalculation could follow the wrong dependency order.** The verifier now checks build provenance and uses existing macro policy for the generated desktop copy. Workbook-local recalculation follows workups, schedules, item aggregates, then captures, with a manual-mode fixture prepared. These code paths remain unexecuted in native Excel.

## Open finding

### P3 — The change warning fill also matches Unchanged

**Location:** `workbooks/quantity-standard/support/build-quantity.mjs:153`.

The Change conditional format searches for the substring `changed`, which also occurs in `Unchanged`. The final MPT preview consequently gives unchanged records the same orange warning fill as changed records. The text states and calculations are correct; this is not a preview delivery blocker.

**Reproduction:** Inspect the MPT Change cells for MT-001 through MT-004: the saved state is Unchanged, but the substring rule matches them.

**Recommended fix:** Use a formula or exact-state rules for Added, Retired, Changed quantity, and Inputs changed; same qty, leaving Unchanged neutral.

## Native limits and plan status

No native Excel session, VBA compilation, macro execution, editable Excel web session, actual print pagination, or browser paste-values workflow was exercised. Successful export, static checks, equivalent-formula tests, and correct cached values do not establish those behaviors. Native validation still needs to cover row expansion/sort, fresh accepted reviews, multiple retained baselines, rollback, manual calculation mode, retirement/reinstatement, and browser/desktop parity.

The desktop support is prepared and source-reviewed, but the genuine Excel-built `.xlsm` has not been delivered. The browser and native print setup also use different width policies; actual native pagination and readability require inspection. The artifact renders are visual previews, not print-preview evidence.

**Assessment:** Share the reviewed XLSX as a populated preview with these limits stated. The P3 color cue can be addressed in a later polish pass. Do not describe the full approved plan or native desktop workflow as completed until the remaining native deliverable and checks succeed.
