# Pub 408/2026 ledger implementation

Source baseline: local 2026 Initial Edition. Later changes unchecked by user-approved fallback after browser approval service HTTP 404.

- Extraction and catalog enrichment: complete. 1,522 source pages, 343 numbered sections and 17 supporting provisions; 12,530 exact codes.
- CSV/JSON export: complete. 9,909 requirement records, 3,678 relationship records and 103 original bids. All CSV fields match JSON.
- Workbook: complete. Native PDF and section-to-requirement hyperlinks, filters on all eight tables, frozen identifiers, full source text and typed dates/numbers.
- Independent source reconciliation: all assigned source body text survives extraction; mapping counts, dates, bids and source hashes pass.
- Final read-only review: scoped parser/context defects resolved or visibly flagged. 22 behavioral regression tests pass.
- Saved workbook cell comparison: complete. Every data field and source inventory value matches JSON; 27 independent checks pass.
- Visual verification: complete. Style-preserving excerpts read from the final saved XML and imported for rendering of every tab, source inventory, field dictionary and detailed requirement links. Full-file import was memory intensive, so the independent all-cell XML audit covered the full workbook while saved excerpts covered visual layout.
- Final package: workbook, seven CSV tables, consolidated JSON, README, hash manifest and verification report.

Rebuild: run extract_ledger.py, build_workbook.mjs, materialize_links.py (native links avoid unsupported toolkit HYPERLINK evaluation), verify_package.py, saved_preview_extracts.py, reopen_workbook.mjs and package_outputs.py. PDF font-map formula gaps and repeated printed locators remain visible in Coverage. No application or original workbook changed.

Ruling: Work in the user-named output directory; no Git branch/worktree or application changes. The required source catalog is untracked in the current checkout, and the deliverable is a standalone artifact package.
Ruling: Automated section links do not establish item payment applicability. Individually matched payment references require description plus exact unit evidence. Legacy codes remain unmatched.
