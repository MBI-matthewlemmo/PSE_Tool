# Verification — October 6, 2026

The local workflow passed **87 Python tests** (46 domain, 35 workflow, five HTTP API, one artifact integration) in 25.378 seconds. After final XLSX presentation changes, the artifact test passed again. **15 JavaScript helper tests** passed; app/export syntax and `git diff --check` passed.

The actual HTTP API was exercised end to end with independently authenticated engineer/reviewer sessions. A sample project contained standard/custom items, area/lump-sum quantities, evidence, an allowance, custom justification and incidental decision. Unreviewed release was rejected. A 30-to-36 SF revision reopened affected reviews while preserving the unrelated item approval. Re-review produced a $1,640.00 demonstration release in `output/acceptance`.

Export checks cover XLSX/DOCX/PDF contents, exact long-decimal preservation, evidence bytes, idempotent downloads and mismatched-snapshot rejection. All four XLSX schedules and the PDF summary were rendered and visually inspected. DOCX contents passed checks; visual pagination is unverified because LibreOffice is unavailable.

Independent reviews corrected stale approval fingerprints, dependency invalidation, malformed justifications, relationship collisions, duplicate provenance, source metadata/authority bypasses, replacement matches, costing method switches, spreadsheet precision and concurrent/partial export caching. Direct source downloads and packages detect hash drift. See `domain-review.md` and `application-review.md`.

Nine copied local references were rehashed against originals; all bytes and source modification timestamps matched. Network-drive discovery was unsuccessful; no network-drive files were changed.

## Limits

- Automatic approval rejected opening `http://127.0.0.1:8765` because its service returned a deployment 404. Browser verification remains unavailable; no alternate browser surface was used to bypass the denial.
- Live PostgreSQL, shared deployment, managed identities and backup/restore/load testing are unverified.
- Native ORD, AutoTAB/ECMS/EDMS formats and current PennDOT policy applicability require verified integration/source contracts.
- Configured Git remote: `lemmomatt-alt/PSE_Tool`; connected account returned 404 when listing branches. Edits remain local and uncommitted; protected `.git` writes blocked branch creation earlier.

Graphify's code layer was refreshed and queried for quantity/review/release dependencies. Generated output remains local and excluded from Git.
