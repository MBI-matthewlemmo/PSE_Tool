# Excel recovery investigation — 2026-10-07

The user opened the generated workbook in Excel and received a recovery log removing formula records and table records from the formula-bearing sheets. The previous structural checks did not detect this native file-format incompatibility. They do not establish that Excel can open the workbook.

Preserved the unchanged rejected file as `workbooks/quantity-standard/support/debug/pre-repair-20261007.xlsx`. The user closed it without saving Excel's repaired version.

Investigation found 1,542 stored worksheet/table formula elements using Excel UI current-row `@` shorthand. Excel-compatible writers expand this shorthand to `[#This Row]` in the stored formula syntax. The finalizer now normalizes current-row references while preserving quoted evidence/formula text. A regression check first failed on the rejected file, then passed after the normalization.

The shared authoring definition, table layout, measurements, frozen history and cost calculations remain unchanged. The full rebuild passed all 17 equivalent-formula checks, all three stored-formula regression tests, structural validation of 14 worksheets and 17 tables, and parity of all 972 capture fields. Read-only comparison with the rejected file confirmed all 3,920 populated values, cell formatting, table names, panes and merges were preserved. Both external reference workbooks retain their original hashes. Desktop packaging static checks passed; native macro execution remains outside this repair.

The corrected workbook SHA-256 is `6e7ef29bcee2ba111cb069024266368101afddda043b433a10a48395147b519a` (220,839 bytes). On 2026-10-07 the user reopened this saved replacement in Excel and confirmed: **“Opens without a repair warning.”** This confirms clean native opening of this snapshot. It does not establish the outstanding native recalculation, row expansion, browser workflow or macro acceptance checks from the original workbook plan.

The [independent repair review](quantity-workbook-repair-review.md) found no Critical or Important issues. It validated all 17 table schemas and all stored formula transformations against the conventional serialization behavior. Native formula-display normalization remains an acceptance check for FORMULATEXT-based workup signatures; historical reviews are preserved and the affected current demonstration record already requires review.

Automated native Excel verification was attempted through a proposed hidden-instance launch. Automatic approval review failed with HTTP 404 before execution. This was a service failure, not an unsafe-action determination. No alternate native launch or security change was attempted. The user's subsequent clean-opening confirmation provides the native opening evidence for this repair.
