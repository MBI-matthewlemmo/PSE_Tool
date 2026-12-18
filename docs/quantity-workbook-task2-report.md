# Task 2 desktop packaging validation

Prepared on 2026-10-07. Native desktop delivery remains blocked. No `.xlsm` was fabricated, no source VBA/ActiveX binary was reused, and no Excel security setting was changed.

## Executed validation

`workbooks/quantity-standard/support/desktop-support-tests.ps1` was run after implementation and passed five checks: required support files, PowerShell parsing for both native scripts, actual contract validation without launching Excel, rejection of an output outside the quantity-standard directory, and rejection of a reference workbook input. The test first failed because the required support files did not exist. Contract/path tests exercise `Build-Desktop.ps1 -ValidateOnly`, which performs no COM creation.

Readable source and scripts are in `support/PSEQuantityWorkflow.bas`, `support/Build-Desktop.ps1`, and `support/Verify-Desktop.ps1`; usage is in `support/README-Desktop.md`. The module follows table/column names from the contract and locates ListObjects inside ThisWorkbook. Its control addresses, discipline prefixes, and calculated columns are checked against the generated contract by the packaging preflight. It copies current worksheet signatures, freezes historical values as text where necessary, and validates source/capture/review coverage before baseline append. Baseline error paths restore selected baseline and attempt rollback to all original historical row counts. Add row also rolls back both source and capture row counts on failure.

The packaging source sets automation security to force-disable before opening the exact generated browser workbook, verifies a generation receipt, imports only the new readable module, adds four visible form buttons, and calls Excel SaveAs format 52. It writes a native build receipt with exact paths and SHA-256 hashes for desktop, browser, contract, and readable module. The verifier checks that receipt before opening a disposable desktop copy under ByUI macro policy (AutomationSecurity 2) with events disabled, verifies embedded source, and explicitly runs only the four cores. Existing organizational policy may prompt or block execution; no security policy is changed. Browser opening remains force-disabled. It opens no original workbook and controls no existing Excel session. The script finalizes Tabloid landscape multipage schedules at 85%, letter portrait workups including the editable table after a page break, and recalculated caches. These print settings are prepared code, not observed native output.

Review corrections prepared without native execution: workflow recalculation now follows explicit workup → source schedules → item register → capture dependency order twice, confined to ThisWorkbook. The verifier includes a manual-calculation workup dimension edit and schedule/item/capture assertions. Add Calculation expands the source print area after append. Workup page headers are generic; each page's actual calculation/source/evidence labels identify its proof.

## Unavailable validation

The parent task's Excel COM probe failed with `0x80080005`. An unsandboxed launch and browser inspection were not executed because automatic approval infrastructure returned HTTP 404. This support task did not retry native launch through another route or bypass the approval boundary.

VBA compilation, actual macro execution, genuine desktop SaveAs, native print inspection, native cache parity, and an editable Excel web workflow were not executed. The native verifier is prepared to run the parameterized cores against disposable copies and report failure or unavailable when Excel/project/macro policy blocks execution. It includes a real mid-append error fixture using a protected item history table relocated only in the disposable copy, then checks all historical values/counts and the selected baseline are restored. Its existence and PowerShell parse success do not count as a passed native verification run. Baseline failure rollback beyond static source inspection also awaits native execution.

## Remaining native steps

Run the shared generator and record the final `support/generation-receipt.json`. Then run `Build-Desktop.ps1`, `Verify-Desktop.ps1`, inspect printed schedules/workups, and retain the native verification JSON. Report the desktop workbook only after Excel has created it successfully. Existing organizational policy must permit VBA import and explicit macro execution; the scripts do not alter that policy.
