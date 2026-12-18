# Independent workbook corruption-repair review — October 8, 2026

**Repair specification verdict: PASS. Repair quality verdict: PASS for the identified package-order defect. Native Excel opening: PENDING.** No Critical or Important defect identified in this narrowly scoped repair. The user's native rejection supersedes the October 7 static/preview PASS; that earlier review missed compatibility-node placement and did not establish Excel usability.

Reviewed the repair narrative, review package, actual finalizer patch, SDK metadata/audit implementation, repair receipt, rejected backup, corrected workflow and original comparison workbook. No previously passing tests were rerun; independent read-only package comparisons were used to assess preservation and diagnosis.

## Independent evidence

- Corrected output SHA-256: `39ae6ce14719d9ba9de17f22e5d29d7f21adf73b1b9774172e9682d03e37a948`.
- Rejected backup SHA-256: `47bb5aeec24b8776e122a3c2fa0d3d02fd8dfc86e747a5a2698c7e20a78cf483`.
- Original comparison SHA-256 remains `08170e704a069a87b9946d80801feca8959488fea2f507ccfd4be90b749449ba`.
- Rejected and corrected ZIP inventories are identical. **Only `xl/workbook.xml` differs.** All worksheet, formula/cache, style, table, drawing/image, evidence and historical record parts remain byte-for-byte unchanged.
- The workbook root attributes and namespace maps are identical. Unordered serialized root-child contents are identical. Thus the repair changes ordering, not workbook values or child content.
- Rejected root order placed AlternateContent and revisionPtr after extLst. Corrected order is fileVersion, workbookPr, AlternateContent, revisionPtr, bookViews, sheets, definedNames, calcPr, extLst — exactly the original comparison sequence.
- The saved SDK Workbook particle is a Sequence and explicitly places Office absPath immediately after workbookPr and before workbookProtection/bookViews. AlternateContent containing absPath after extLst violates that effective sequence. Restoring it to its original position addresses the concrete defect. Restoring revisionPtr also preserves the original Office extension placement.
- `workbooks/quantity-standard/support/finalize-selection-workflow.py:175` derives the complete order from the source's qualified element tags. Lines 176–178 reject unknown new root tags and retain that complete sequence instead of ranking unknown Office nodes last. This directly prevents recurrence for the supplied source.

The root's fresh evidence records two regression tests failing before and passing after repair, plus seven saved-workbook feature tests passing. Their scope supports the identified repair. The custom SDK metadata audit is an attribute/sequence check, not a full Open XML validator: it does not establish every cardinality, datatype, compatibility choice or Office-specific constraint. Successful native reopening is therefore still required to establish that the workbook is usable in Excel; correcting this defect does not prove it was the sole cause of rejection.

The native Computer Use inventory was blocked before execution because automatic approval review returned HTTP 404 for an unavailable deployment. No alternate route or security change was used. This reviewer performed no native opening and does not claim a clean Excel repair/open result. Prior calculation and preview evidence remains applicable to unchanged content, subject to the previously documented engine scope and Excel/web limitations.
