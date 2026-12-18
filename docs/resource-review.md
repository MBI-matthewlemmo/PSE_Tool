# Reference review

Sources were read without modification. Nine useful local examples (11,653,690 bytes total) were copied to `resources/project-examples`; source paths, SHA-256 hashes and timestamps are recorded in `resources/manifest.json`. The examples are excluded from Git. No network-drive files were modified, copied, or successfully inspected.

| Resource | Product implication |
| --- | --- |
| Blair Mill signing/tabulation reconciliation workbook | Preserve line-item notes, reviewer questions, source locations and resolution together. |
| Pavement layers by segment and offset workbook | Store segment/location, layers and measurement inputs independently of the aggregate pay quantity. |
| HLR ADA workbook and PennDOT HOP comment workbook | Retain reviewer comments and evidence of response rather than only final totals. |
| Two HLR signing/marking plan snapshots | Preserve drawing revision and measurement provenance; a dated file is a historical snapshot. |
| Blair Mill MPT general-notes PDF | Provide a place for phase, scope and incidental/payment decisions. |
| d-4401.xlsm and cs-4401.xlsm | Useful future template references. Macros were not executed; no exact AutoTAB/ECMS output contract is claimed. |

Already-local references include Publication 408 2026 initial edition, Publication 408 2020 Change 11, an ECMS Section 0201 extract, and District 06 bid records. PDF covers identify the 2026 initial edition effective April 10, 2026 and 2020 Change 11 effective October 10, 2025; the governing edition and subsequent amendments still require project review.

The small Section 0201 CSV contains seven usable item records. The complete master export contains 13,844 rows, about 12,530 item-like records, shifted column semantics, and website/navigation contamination. It is unsuitable for direct authoritative ingestion. The District 06 price export has 103 unique observed rows from 2022–2025; bidder names are unavailable, so explicit bid-rank identities are retained and disclosed. A separate price-history file has repeated observations and a large lump-sum outlier; this supports deduplication and robust comparisons rather than a statewide mean.

Project examples establish interface and evidence needs, not universal PennDOT policy. Publication sections, current item activity, district rules, proprietary approval requirements and special provisions need a reviewed source package before they can become authoritative rules. No regulation was inferred solely from the user's quoted AI material.

## Resources added October 7, 2026

Seven additional files are indexed in `resources/manifest.json` under `reference_files`, with SHA-256 hashes, sizes, supplied filenames, versions read from the content, and applicability notes. They contain six distinct references: both model review guide PDFs are byte-identical. Both supplied copies remain intact. All nine original project examples still match their recorded hashes.

This was a content review of covers, relevant sections, and the cell-report workflow's embedded screenshots. It does not verify current PennDOT publication status or certify every page of the references. PDF page numbers below are one-based file pages; printed page numbers differ in some guides.

| Resource and edition | Useful content and implication |
| --- | --- |
| `Quantifying Cells in ORD 2.docx`; undated, Michael Baker International-branded workflow | MicroStation Reports selects cells, filters on Cell Name, adds Cell Name and Geometry Origin columns, summarizes counts, and exports to Excel. Record the active DGN/model and reference-attachment scope alongside the export. This workflow cannot supply alignment station/offset, and Excel export does not retain report sorting. |
| `Quantities and Earthwork Reporting.pdf`; PennDOT training for ORD CONNECT 2022 Release 3, 10.12.02.4 | Component Quantities uses average end area and is described as approximate/preliminary; clipped corridors can report incorrectly (PDF pp. 23-25). Element Component Quantities uses 3D closed components and supports clipped corridors, but excludes cut/fill (pp. 27-28). Cut/fill mesh generation and named-boundary reports are separate operations (pp. 6, 29-39). Preserve reporting method, boundary, and units with imported quantities. |
| `PENNDOT_ORD Current_Modeling_Standards_Manual.pdf`; Draft Edition, August 2025 Change No. 6 | Defines PennDOT modeling terminology, metadata and design libraries. Chapter 5 lists `PennDOT_Item_Types.dgnlib` and the `Master_Item_Table.xlsx` pay-item picklist (PDF p. 19). These identify useful future mapping sources; the PDF does not supply the actual libraries, picklist data or export schema. |
| `digital_delivery_interim_guidelines.pdf`; Version 2.4, February 28, 2023 | Model detail and information designations qualify whether count, length, area and volume quantities can be relied on (PDF pp. 34-35, printed pp. 27-28). Preserve the model's information level and intended use where available. The Design Quantities section itself says it will be expanded at a future date (PDF p. 61, printed p. 54). |
| `Digital Delivery Model Review Guide_DRAFT-SUBMITTED.pdf`; Draft, February 2025 | Civil Reports supports quantity reports by area/alignment and Excel download (PDF p. 69, printed p. 58). Forms retain model/PDF-linked review issues, status, assignee and comments (p. 76). Element properties illustrate feature, Item Type pay-item data, civil quantities and component stations (p. 133). The guide describes wider ECMS pay-item coverage as future work. `PENNDOT _Digital Delivery Model Review Guide_DRAFT-SUBMITTED.pdf` is an identical copy. |
| `ord-manual17-feature-definitions_1.pdf`; October 2022, ORD 2021 R2 Update 10, WorkSpace 10.10.1V | Explains Feature Definition versus Feature Name, quantity aggregation by mesh Feature Definition, and earthwork Volume Options (PDF pp. 3, 16-18). It explicitly uses FHWA/FLH naming and workspace conventions. Use it to understand ORD behavior; obtain PennDOT definitions from the actual PennDOT workspace. |

## Implications for the quantity workflow

1. A cell-name export can support a first signing takeoff workflow. Its demonstrated columns are Cell Name and Coordinates, with a total-count row. A future import must recognize summaries, preserve the raw report and reference scope, and require an explicit cell-to-pay-item mapping. Cell Name alone is not an element identifier, and neither the name nor coordinates establish an immutable identity for revision replacement.
2. An ORD material report must identify its calculation method and reporting units. The training guide initially reports feet, square feet and cubic feet, with a format option to display cubic yards (PDF pp. 25-26). Conversion, cut/fill classifications and boundary scope cannot be inferred from a material name alone.
3. Native pay-item mapping needs the actual PennDOT Item Type library, master item table and representative exports. A library filename or screenshot does not establish an import contract or confirm that every model element carries an ECMS item.
4. Model maturity and unresolved review issues belong with quantity evidence. The interim guidelines distinguish information levels; this supports recording whether an extracted value is appropriate for the intended design milestone.

The review updates the reference inventory and documentation. The application's existing seed routine reads `files` for its nine demonstration examples and does not synchronize `reference_files` into an existing database. No ORD adapter, workbook calculation, website behavior or live source registry was changed by this review.
