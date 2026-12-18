# Standard project quantity workbook

Open **PSE-Quantity-Browser.xlsx**, then start on **Read Me**. It contains a populated illustrative project, seven discipline schedules, a linked estimate, geometry sketches, an MPT lump-sum cost workup, and frozen baseline/review/change records.

The 2026-10-07 repair replaces Excel UI `@` table references in the saved package with expanded `[#This Row]` references. A regression check covers worksheet and table formulas. The rebuilt file preserves all 3,920 populated values, styles and table layouts. The user confirmed the updated file opens in Excel without a repair warning. See [repair investigation](../../docs/quantity-workbook-repair.md).

The amber cells are inputs. Keep calculation IDs as literal text. Resolve each row's Validation message before reviewing it. The demonstration compares revision R02 with baseline B001; it includes unchanged scope, changed measurements with the same result, added signs, retired signs, and an accepted review.

Use the instructions in the workbook to replace the demonstration data, add calculations, record selected reviews, and append new baselines as values. Current Capture supplies matching calculation and item snapshots. Preserve earlier history tables and retire old scope instead of deleting its history. Item rounding and prices are project decisions; demonstration item codes, classifications, prices, specifications, and sketches are illustrative.

Review records store the entered reviewer, date, and accepted values. Excel does not authenticate identities or provide tamper-proof history. Preserve calculated detail precision; apply the selected rounding rule once at the item aggregate.

Desktop VBA source and native packaging are in **support/README-Desktop.md**. **PSE-Quantity-Desktop.xlsm has not been created.** Native Excel launch and browser inspection were unavailable because the automatic approval service failed before authorizing those actions. The prepared native scripts create the desktop file from the exact generated XLSX without changing Office security settings or opening source workbooks.

Independent arithmetic tests, 17 equivalent worksheet-formula checks, and saved-file structural checks are recorded in support. All 972 captured fields match their source values, preserving blank versus explicit zero. The illustrative estimate is $67,499 against the $67,587 baseline. Actual Excel recalculation, table expansion/sorting, macro execution, print pagination, and an editable Excel browser session remain unverified. Check those before using the workbook for a project estimate or accepted review.

The shared generator is independent of the website. See [shared builder instructions](support/README-Shared.md) and [build-all.ps1](support/build-all.ps1). The implementation and independent review reports are [Task 1](../../docs/quantity-workbook-task1-report.md), [Task 2](../../docs/quantity-workbook-task2-report.md), and [final review](../../docs/quantity-workbook-review.md).

The referenced JCG and Cottman source workbooks were inspected read-only. All generated files are inside PSE_Tool. External evidence changes require updating the recorded revision; this workbook cannot detect edits inside a DGN, PDF, or image.
