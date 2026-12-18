# Independent application review

Reviewed `pse/server.py`, `pse/exports.py`, `pse/seed.py`, workflow authorization/revision handling in `pse/service.py`, and the XLSX export script. Review used local source inspection and pure Python checks. No browser automation was attempted after the browser approval denial. Database proof execution was unavailable in this sandbox: temporary SQLite initialization failed with `unable to open database file`; findings below distinguish static evidence from executed proofs.

## Findings reported for correction

1. **Corrected — Imported quantity provenance could be rewritten through PATCH.** `PSEService.update_quantity` originally froze only `source_id`, then `_quantity_data` merged all remaining request values. A caller could change `source_import_id`, `import_id`, `source_hash`, or the synthetic-source marker while retaining the same source ID. The final implementation freezes those metadata fields, prevents direct manual creation of import provenance, and requires an allowed override category for imported measurement changes.

2. **Corrected — XLSX recalculation could disagree with exact release totals.** The original export converted persisted decimal quantities/prices to JavaScript `Number` and replaced the stored extension with an Excel-style `ROUND(quantity * unit_price, 2)` formula. An executed pure Python comparison demonstrated precision loss: exact extension `9007199254740993.00` versus binary representation `9007199254740992.00`. The final script keeps values above 15 significant digits as exact strings, uses formulas only for numerically compatible values, and restores the authoritative accepted amount if the spreadsheet engine differs. Stored project totals are explicitly exported.

3. **Corrected — Release-package cache could preserve a partial archive.** `build_package` originally wrote `review-package.zip` directly and returned it whenever the final path existed. The final implementation serializes package generation, builds in a separate staging directory, checks ZIP integrity, and atomically renames the archive to its cached filename. Cached downloads verify archive checksums and compare the stored release snapshot to the requested release.

4. **Corrected — Source downloads did not recheck the registered hash.** Direct registered-source downloads now compare the bytes to the source SHA-256 and return a conflict if they drift. A fresh HTTP regression verifies exact evidence download and then rejects a changed file with status 409. Package generation likewise validates evidence hashes before including bytes. Path boundary checks remain in place.

## Issues corrected during review

- UI replacement reconciliation now submits explicit stable source-to-quantity matches and the expected project version. The engineer confirms the displayed matches. Synthetic row IDs and mismatched item units are excluded from automatic matches. A meaningful helper regression test passes.
- UI adds Modified classification and lets a quantity revision update label, location, design revision, phase, and evidence note with a change reason. Item assignment and calculation method remain fixed in that revision form.
- Service now requires the current dependency fingerprint for reviews, tracks quantity review decisions in item dependencies, and checks historical authors for independent parent reviews.
- Service now requires disposition reason and evidence, verifies external-approval reference/evidence at resolution, and rejects scalar/custom justification without the four required text fields. The UI approval field names are aliased by the service.
- Server now returns original binary imports through `/imports/{id}/source`, and maps registered import-source downloads to the preserved original. The service hashes the original bytes separately from normalized CSV. CSV inputs submitted as text preserve the submitted UTF-8 text; XLSX inputs preserve original base64 bytes.

## Other observations

- Session tokens are random, stored as hashes, and use HttpOnly/SameSite=Strict cookies. Mutations require a custom same-origin header and reject a foreign Origin. Stored role authorization is checked inside transactional service mutations.
- Source path resolution rejects targets outside the repository. Uploaded evidence has a generated storage filename and an extension allowlist. Original filenames are encoded/sanitized for download headers.
- Seed accounts use once-generated random passwords. No browser role selector grants authorization. Demo quantities and reference applicability are identified as examples.
- Scenario calculations use server Decimal arithmetic, require positive supplied index values, validate eligible cost against the base, and adjust only the supplied eligible subset. The UI does not persist numeric display conversions.
- The release snapshot includes item/quantity/cost evidence, findings, source metadata, and audit data. The final ZIP includes the snapshot, document hashes, and referenced retained source files/original imports. Export verifies source hashes and reports registry references without retained files in the attachment manifest.
- XLSX reading uses cached values without macro execution, imposes expanded-size/column limits, and rejects formulas lacking cached values. Worksheet selection uses lexically sorted `sheetN.xml` names rather than workbook relationship order; users should use the documented canonical first-sheet/value export until a relationship-aware selector is implemented.

## UI verification

`node --test --test-isolation=none tests/ui.test.mjs`: **15 tests passed** after the reconciliation, source-authority, cost-revision, and decimal-difference fixes. `node --check web/app.js` and `node --check web/ui.js` pass. No raw `innerHTML`, `outerHTML`, or `insertAdjacentHTML` rendering occurs in the interface. Browser layout and workflow verification remain unavailable because the browser action was denied by automatic approval; root continues local API and artifact checks.
