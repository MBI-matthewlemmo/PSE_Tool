# Independent quantity-selection review

**October 8 update:** Excel rejected the final October 7 file as corrupt and unrepairable, then removed/repaired seven tables after the first packaging repair. The historical static/preview verdict below does not establish native compatibility. See [packaging repair](quantity-selection-corruption-repair.md) and [table repair review](quantity-selection-table-repair-review.md). The second repaired snapshot (`e2fbfd2d2ad4b210fa43b2f46fac73cca9cca633162ec73631d94f11d2d64b4c`) awaits native reopening.

## Task 1: catalog review — 2026-10-07

**Specification verdict: PASS for Task 1.** **Quality verdict: PASS with one minor documentation clarification.** No Critical or Important findings identified. Workbook workflow compliance is pending the final workbook review.

Reviewed the design, implementation plan/global constraints, catalog report, review package, actual cleaner, saved item-catalog.json and catalog-quality.json, and prefix source metadata. Existing passing tests were not rerun. Read-only SHA-256 checks independently matched both saved outputs and all three source files to the implementation report.

Evidence:

- The saved root array retains the required record fields and text prefix/suffix/code. The four required examples have SF, LB, EA and LF respectively, with leading zeroes and historical-source verification flags intact.
- The parser uses complete code matching and prefix agreement, explicit normal/detail/known-shifted branches, and navigation rejection (`workbooks/quantity-standard/support/selection-catalog.py:80`). No unsupported dimensional inference or substring unit mapping was found. The exact unit dictionary keeps Ton/Tonne, vertical units, money, sets and unknown units distinct (`:30`, `:77`).
- Saved quality counts balance: 13,851 input records = 12,537 accepted + 1,314 rejected; 12,537 accepted = 12,530 unique + 7 duplicates. All rejected records are recorded as navigation. The seven saved duplicate entries identify master and supplement physical lines and show no conflicting fields. First-accepted precedence and retained-record conflict flags are explicit (`:195`, `:218`, `:225`).
- Source paths, physical start lines, schema identifiers and raw units are retained; source fingerprints match the current read-only inputs. All current-ECMS claims remain explicitly unverified. The recorded prior full source/output audit and 15 passing behavioral tests support broader coverage; this review did not repeat those tests or the entire row-by-row audit.
- Prefix suggestions were compared with the prefix knowledge base. They are explicit and broadly consistent; unfamiliar families remain Unassigned. Every record marks project discipline as editable and requiring confirmation. The catalog does not establish an engineering payment or rounding rule.

Minor clarification: the report states that all bridge/structural families remain Unassigned, but prefix 0505 (Bridge Approach Slabs) is intentionally suggested as Roadway & Drainage (`support/selection-catalog.py:62`; actual saved code 0505-0001). This is a plausible editable pavement routing choice, not an Important catalog defect. Narrow the report wording to avoid implying that every bridge-related item is Unassigned.

Scope limits: this verdict establishes catalog review only. Stable workbook IDs, actual editable discipline routing, proof/evidence binding, baseline preservation and Excel desktop/web behavior require the subsequent workflow review. No workbook, source, code, Git or security settings were changed by this reviewer.

## Task 2: provisional source-logic review — 2026-10-07

**Specification verdict: NOT YET PASS. Quality verdict: CHANGES REQUIRED.** Five Important findings below; no Critical finding identified. These findings concern the current builder source, not a completed workbook. Export, final caches, XML, previews and final preservation receipt were unavailable at review time. No previously passing tests were rerun.

### Important findings

1. **W1 — Retired sections prevent active replacement.** `workbooks/quantity-standard/support/build-selection-workflow.mjs:104` checks overlap across every section without a Record State criterion. Retiring SEC-01 and adding a replacement for the same item/alignment/side/phase/stations still flags overlap; item Validation at line 137 rejects any non-Ready Section Check, preventing a usable replacement estimate. Skip overlap for retired records and compare active records against active records while retaining the retired record for review/history. Verify retirement plus an overlapping active replacement, not merely retirement in isolation.
2. **W2 — Proofs omit governing inputs outside stripe calculations.** The Section Workups field list at `:119` only exposes measured length, count and coverage. It omits Method, Width, Depth, measured area, Manual Qty/Manual Basis and stage/day inputs. An area, volume, manual or device-day result therefore lacks the inputs needed to substantiate the displayed quantity in its own proof block. Include the method and its governing measurements/basis, retaining notes and image space. The design requires each record's proof to show measurement inputs.
3. **W3 — Sorting a discipline schedule breaks the proof return link.** At `:122`, Open measurements embeds the original literal schedule row. After sorting the discipline table, the proof quantities remain keyed by Calc ID but its return link reaches whichever calculation now occupies that row. Derive the target row from the proof Calc ID using MATCH against the discipline Calc ID column. Verify a discipline sort, not only swapping assignment input cells.
4. **W4 — Some editable provenance inputs do not invalidate review.** The new signature list at `:91` omits Source and Input Units, although they remain schedule inputs and capture/history fields. Editing either after an accepted review leaves Signature unchanged and can preserve Accepted. Include these input fields in the signature; assess Parent Item and Workup ID similarly if retained as meaningful editable inputs. Station changes and proof note/revision edits are already included correctly.
5. **W5 — Catalog sorting invalidates search result positions.** Search Match at `:59` returns the original authoring ordinal as a numeric literal. A catalog table sort carries that formula/literal with its item, but Item Search at `:65` treats the ordinal as the current INDEX row. Searching a code after sorting can therefore show a different code. Compute the current table-relative row or retrieve results by stable item key. Confirm exact-code search after sorting the catalog.

### Other reviewed behavior and pending evidence

- Item Selection uses exact-key lookups and explicit Custom/Modified description, unit and specification inputs. Project discipline is separately editable; assignments detect a discipline mismatch.
- Schedule metadata, quantities, evidence and proof display are generally looked up by permanent Calc ID. Blank/zero is deliberately distinguished through ISBLANK and ISNUMBER guards. These are source findings, not native Excel execution results.
- Active-only item summation and zeroed retired quantity are explicit. Component/Incidental extension remains zero and component cost remains separate through inherited formulas. Lump Sum restricts an item to one active section but still depends on an engineer entering the intended manual quantity and basis; no current payment-rule conclusion is inferred.
- Calculation capture/history gains explicit section metadata. Item history keeps its schema and captures added identity/provenance through the signature. The finalizer starts from the original package and attempts to retain original cells/parts. Saved output must substantiate preservation before a final verdict.
- Capacity and manual extension steps are disclosed, with literal IDs and proof references that must be updated together. Proof imagery changes require manual screenshot/source revision updates, which is explicitly documented.
- Actual desktop Excel and Excel web behavior remains unverified. Final review must distinguish bounded A1 equivalent-engine checks, saved native formulas/XML and any actual native execution.

## W1–W5 fix re-review — source only, 2026-10-07

All five findings are **ADDRESSED IN SOURCE**, with saved-artifact and execution confirmation still pending. This supersedes the open source-logic status above; it does not yet establish a final workbook PASS. Reviewed only the affected builder/finalizer logic and did not rerun tests.

| Finding | Status | Current evidence |
|---|---|---|
| W1 retired overlap | ADDRESSED | Builder line 110 supersedes the earlier formula: retired rows return Ready after assignment checks; overlap COUNTIFS includes Record State=Active. Retired measurement validation also retains assignment/evidence requirements without demanding new measured dimensions (line 91). |
| W2 proof inputs | ADDRESSED | Builder line 129 adds Method, Width, Depth, measured area, Manual Qty/Basis, stages, days, Basis Confirmed and Scope by keyed lookups alongside existing length/count/coverage. Final preview must show these fields legibly. |
| W3 sorted schedule return link | ADDRESSED | Builder line 128 computes the Open measurements destination with MATCH of the proof Calc ID against the discipline Calc ID column. The +6 header offset matches the current discipline tables. |
| W4 provenance signature | ADDRESSED | Builder lines 94–97 include Source, Input Units, Parent Item and Workup ID, plus selected Spec Reference, Catalog Status and Source Reference. These contribute to the exact signature used for acceptance. |
| W5 sorted catalog search | ADDRESSED | Builder line 61 uses current ROW()-6 rather than the original literal ordinal. Finalizer lines 116–117 replace this with ROW()-ROW(tblCatalog[#Headers]) in stored cell formulas. This removes the sort-dependent stale ordinal. |

The named SelectionIDs validation is conventional in the finalizer (lines 118–121, 153). The 25-result search limit is disclosed in the current builder; narrow the query or use the complete catalog for additional results. The current engine run specializes unused records and cannot establish full-capacity evaluation. Final reporting must retain that scope limit and must verify native formulas are restored in the saved workbook. Final source-preservation receipt, XML/metadata checks, affected scenario results and previews remain pending. Desktop Excel and Excel web execution remain unverified.

## Saved candidate review — 2026-10-07

Candidate reviewed: `workbooks/quantity-standard/PSE-Quantity-Workflow.xlsx`, SHA-256 `3f39a9e6fb7acbfd8222642deb865f0a02469d3b2ea0846c5df902bdf1586851`.

**Specification verdict: implementation covered, pending final navigation-cache repair. Quality verdict: one known Important issue remains.** W1–W5 fixes are present in the saved native formulas. No new Critical finding identified.

**W6 — Important, known and being repaired:** 669 saved navigation cells contain the artifact engine's `HYPERLINK is not implemented...` diagnostic as their cache instead of the friendly label. For example Quantity Sections Q7 and Section Workups F6 have correct native HYPERLINK formulas but diagnostic display text. This obscures the required navigation in cache-based viewers/previews before Excel recalculation. Store the correctly evaluated friendly label while preserving the native hyperlink; confirm the repaired saved package and affected previews.

Independent saved-package inspection confirmed:

- Item Selection C7/D7 are text caches `0960`/`0002`; Item Selection B7 is the exact code. Renderer display of 960/2 is not loss of the saved string values.
- Twenty worksheets retain the fifteen original worksheets in their original relative order. Twenty-one tables match contract ranges and headers exactly. Calc history/capture end at AX; item history/capture occupy BB:BU without overlap.
- All internal OOXML relationship targets resolve. SelectionIDs refers to Item Selection A7:A106, and Quantity Sections C7:C146 uses that name for list validation. No VBA part exists.
- Saved native formulas retain keyed proof lookups, the MATCH-based return link, active-only overlap, expanded proof inputs and corrected catalog row positioning. No `Verification scope exceeded` expression/string was found in saved worksheet XML.
- Zero typed Excel error cells exist. Saved Project & Estimate K17/P17/Z17 contain repaired numeric/signature/review values. The earlier `selection-errors.ndjson` still contains pre-repair errors; it must be labeled as historical or superseded by a clearly identified final audit.
- The thirty recorded engine cases all pass: exact code/unit metadata, both DY4 quantities (30,000 and 50,000 LF), their 80,000 LF aggregate, individual proofs, blank versus zero, retirement exclusion, unchanged-quantity station recheck, discipline mismatch, notes recheck, assignment reorder and a third slot. These cover the specified bounded active-record scope; they do not establish all prepared slots or native Excel behavior. Existing tests were not rerun by this reviewer.

Visual inspection of Instructions, Item Selection, Quantity Sections and Section Workups shows the first-use sequence, paired proof blocks, governing inputs and reserved image space. Wide selection/assignment views require horizontal scrolling; description text is clipped in the single-row overview but remains available in the proof. Instructions are readable and disclose manual capacity extension, history steps and Excel limits. These are artifact previews, not native print-pagination evidence. The Section Workups preview reviewed still displayed the known hyperlink diagnostic; refresh after repair.

The preservation receipt reports the source SHA-256 unchanged (`08170e704a069a87b9946d80801feca8959488fea2f507ccfd4be90b749449ba`) and retains original parts where untouched. Existing saved-workbook feature assertions explicitly compare every original Baselines/Reviews/Change Log cell value and original relative tab order. Final delivery must continue to identify the original comparison workbook and separate workflow copy. Desktop Excel, Excel web and native print behavior remain unverified; no macro functionality is claimed.

## Final closure — 2026-10-07

**Final specification verdict: PASS within the explicitly documented verification scope. Final quality verdict: PASS; no unresolved Critical or Important findings.** W1–W6 are closed. This final verdict supersedes the provisional and candidate verdicts above.

Final reviewed workbook: `workbooks/quantity-standard/PSE-Quantity-Workflow.xlsx`, **SHA-256 `47bb5aeec24b8776e122a3c2fa0d3d02fd8dfc86e747a5a2698c7e20a78cf483`**, **1,336,809 bytes**. The updated preservation receipt matches this hash. Earlier hashes in this report identify superseded candidates.

Scoped final checks confirmed all 669 native HYPERLINK cells have nonblank friendly-label caches; no implementation-diagnostic or verification-scope placeholder remains. Section Workups F6/F35 display Open measurements. C7/D7 retain text `0960`/`0002`. The original comparison file still hashes to `08170e704a069a87b9946d80801feca8959488fea2f507ccfd4be90b749449ba`.

The finalizer now restores namespace declarations referenced only by `mc:Ignorable` when ElementTree serializes changed parts. An independent inspection of all saved XML found **zero dangling Ignorable prefixes** across the ten parts containing those compatibility lists. This scoped hardening check does not substitute for opening the file in Excel.

Final Section Workups and Pavement Markings previews were inspected: friendly navigation labels are clean, governing input fields remain visible, station/location and evidence text wrap, distinct 30,000/50,000 LF proofs and screenshot areas remain legible. The post-repair error evidence now explicitly reports zero error caches across 35,625 registered formula caches. The root reports the seven saved-package tests passed again after the final changes; this reviewer did not repeat those passing tests.

Limits remain material and explicit: no native desktop Excel or Excel web opening/recalculation was performed for this revision; native print pagination and arbitrary capacity extension are unverified. Engine behavior checks cover two item slots/three calculation slots plus the recorded scenarios, with unused branches specialized during artifact verification; stored native capacity formulas remain intact. Thirty engine cases and seven saved-package tests support the delivered example and structure, not unrestricted Excel certification. Current ECMS applicability, quantities, payment basis, rounding and prices require engineering confirmation.
