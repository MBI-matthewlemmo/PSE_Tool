# Pub 408/2026 engineering item ledger

Baseline: the supplied **2026 Initial Edition**, effective April 10, 2026. Later 2026 changes are **unchecked**. The online update check was prevented by the approval service returning HTTP 404; delivery uses the selected local baseline.

The package contains the filterable Excel workbook, seven matching CSV tables, and a consolidated JSON dataset with the page-text archive. It covers 1,522 PDF pages, 343 numbered specification sections, 17 supporting provisions, 12,530 unique historical ECMS item codes, 9,909 requirement records, and 103 original historical bid observations.

## Using the files

- Start with the workbook's **Read Me** and **Coverage** tabs. Item Ledger provides exact item codes and catalog metadata; Section Reference, Requirements and Relationships retain the engineering evidence.
- CSV tables: `items`, `sections`, `requirements`, `relationships`, `bids`, `sources`, and `coverage`. Arrays are JSON-encoded inside CSV cells. Import codes, prefixes, suffixes, districts and source references as text to preserve leading zeroes. Blank CSV/Excel cells correspond to JSON null.
- Join `item_id`, `section_id`, `requirement_id` and other stable IDs across formats. Repeated printed clause labels do not identify a unique record; use the requirement ID, heading and page together.
- Numbered continuation records retain long text. Sort by group/clause ID and `part`, then concatenate the text fields in part order. Summaries are excerpts; `[...]` marks shortened presentation.
- Workbook PDF links resolve to `../../Old/408_2026_ie.pdf` from this output directory. After relocating the workbook, reconnect the links to the supplied PDF. The source itself is identified by SHA-256 in the source inventory.

## Mapping and limits

8,917 items link by exact ECMS prefix to a numbered section; 3,613 have no direct section match. These are section-level links. Individual payment references are populated only for specific pay descriptions with an exact unit match. Legacy prefixes are not rewritten and similar descriptions do not transfer requirements. No evidence-based legacy candidate links were established.

Historical catalog status does not establish current ECMS availability. Only the seven Section 0201 detail records supply use dates. Bid History retains the original 103 observations for six Section 0201 codes in District 06 during 2022–2025. It includes actual quantities, units, letting dates, ranks and unit prices. Bidder names are unavailable; recommended prices are not calculated. The 700-row price-history file copying the same observations across seven codes is excluded.

The source TOC differs from the physical body page counts for Sections 480, 482 and 1108. Six DSPs listed in the TOC have no separate body text in the supplied PDF: DSP1, DSP2, DSP3, DSP10, DSP11 and DSP14. All are flagged in Coverage.

Tables and flowcharts retain their page references and source text. They have not been converted into executable engineering rules. Six pages contain 27 unmapped formula glyphs; read those equations in the original rendered PDF. Extracted U+FFFE nonbreaking hyphens are normalized to ASCII hyphens for valid Excel XML; the original extraction remains in JSON `raw_text`.

Requirement categories are navigation tags from headings and keywords. Payment relationships preserve source text, enclosing qualifiers, exceptions and page references. Repeated printed labels, unresolved references and formula/text limits remain visible. Contract plans, special provisions and governing effective dates determine applicability.

## Verification

The extraction checks exercise wrapped headings, optional punctuation, deep nested labels, parent qualifiers, negative payment wording, reference lists, separate-pay bullets, continuation text, exact mappings and bid identity. Independent package verification checks original source hashes, all item codes, every assigned page body, source inventory, all CSV/JSON fields and every exported data cell. The workbook is reopened for visual review of all seven tabs. Verification evidence and reproducible scripts are in the workspace's `support` directory.
