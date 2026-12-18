# Excel recovery repair review — 2026-10-07

**Assessment: no Critical or Important findings in the serialization repair.** The user reported that the rebuilt workbook opens in Excel without a repair warning. This confirms the reported opening failure is resolved for the delivered file; native recalculation, sorting/insertion, formula-text display, and workflow acceptance have not been independently exercised by this review.

Reviewed file: `workbooks/quantity-standard/PSE-Quantity-Browser.xlsx`, 220,839 bytes, SHA-256 `6e7ef29bcee2ba111cb069024266368101afddda043b433a10a48395147b519a`. Preserved rejected file: `support/debug/pre-repair-20261007.xlsx`, SHA-256 `fe4636864ef83b87c6e20eb8b04da78b01a1bd944edf1ad5db74a0456d8368ab`.

## Evidence

- Compared all 1,647 worksheet and table formula elements against the rejected file. Exactly 1,542 changed, and each change equals the serializer's current-row normalization. No formula elements were added or removed. Quoted formula/evidence literals remain unchanged.
- Independently compared every normalized formula to bundled XlsxWriter's table-formula serialization after expressing simple headers in the equivalent bracketed UI form. All matched. The unqualified stored `[[#This Row],[Header]]` references are inside their owning tables and resolve to actual headers.
- Checked all 17 tables against official Open XML SDK schema metadata: table, table-column, calculated-column-formula, and table-style namespaces, allowed/required attributes, typed boolean/integer attributes, child order, and occurrence counts passed. All 486 table columns and 162 calculated-column formulas were included. Missing `autoFilter` is schema-optional and does not explain recovery removal.
- Confirmed unique table IDs, unique column IDs, matching table column counters and ranges, valid tablePart relationship IDs, and all 38 internal relationship targets. ZIP integrity and content-type override targets passed. Cell addresses are unique; style indices and formula cache data types are valid.
- Formula text has balanced parentheses, at most 15 levels of nesting, and a maximum stored length of 4,200 characters. These are below Excel's 64 nesting-level and 8,192-character limits. All 19 worksheet `FORMULATEXT` calls retain the required `_xlfn.` prefix; the rejected file already had that prefix, so it is additional hardening rather than the observed repair's cause.
- Opened the package for inspection with openpyxl 3.1.5 without saving it: 14 sheets and 17 tables loaded with no warnings. This is a structural read, not native Excel verification.
- Root's completed pipeline records three serialization regressions, 17 equivalent-formula checks, 972 capture-field comparisons, and preserved values/formatting for 3,920 populated cells. This reviewer independently checked the formula/package aspects above; those equivalent-formula checks do not execute Excel's native parser.

The combined before/after comparison, conventional stored syntax, matching failure distribution, and user-reported clean opening support current-row `@` serialization as the cause of the recovery failure. No separate formula/table package defect was found in this review.

## Remaining acceptance limit

`FORMULATEXT` contributes to exact review signatures. The workup table has one data row, so Excel's display normalization of `#This Row` and `@` still warrants a native recalculation check. The current workup-linked RD-004 record is already `Needs review`; there is no accepted R02 workup-linked review. Any display-only signature difference would preserve literal R01 history and conservatively require review, but could alter the current change classification. No behavior change was requested from this unverified possibility.

The parent reported automatic approval infrastructure failed with HTTP 404 before a native launch. This reviewer did not launch Excel, use an alternate UI route, change security settings, inspect artifact-tool internals, or author workbook contents. Only this review document was written. Native opening is **user-reported clean**; automated native recalculation and workflow acceptance remain unverified.

Schema reference: [Open XML SDK spreadsheet schema metadata](https://github.com/dotnet/Open-XML-SDK/blob/431ab05cf160248cc3885a4a766026d4f8243792/data/schemas/schemas_openxmlformats_org_spreadsheetml_2006_main.json), retrieved read-only through the GitHub connector.
