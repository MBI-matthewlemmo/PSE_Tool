# PSE Companion

A working first version of the PennDOT quantity-to-estimate companion. Engineers record measurements and their evidence, connect quantities to pay items and specifications, select prices, document scope decisions, and obtain independent review before issuing a fixed release.

## Start locally

From this folder in PowerShell:

```powershell
.\Start-PSE.ps1
```

Open [PSE Companion](http://127.0.0.1:8765). Sign in using `engineer`, `reviewer`, or `administrator` and the randomly generated passwords in `data/local-credentials.txt`. Passwords are created once; restarting preserves work and accounts. The file and database are excluded from Git. Stop the terminal process with Ctrl+C.

`Start-PSE.ps1` selects the bundled Codex Python runtime when available, then falls back to Python 3.11 or newer. Core startup needs no downloads. Export generation uses bundled Node, `@oai/artifact-tool`, python-docx and reportlab. On this machine the dependency root is `%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies`. The local `scripts/node_modules` junction exposes those existing modules without changing them.

Use `python -B run.py --no-demo` on a new database to create accounts and references without the demonstration project. This option does not erase an existing database. The default binds to your computer only. The current app is a local pilot; shared hosting needs the deployment work described below.

## Try the workflow

1. Open **Demonstration · Roadway & signing**, or create your own project with district and estimate date.
2. Add pay items with unit, price basis, specification text, and governing source/edition. Standard, custom, modified, and proprietary classifications are supported. A custom or modified item requires structured engineering justification and reviewed documentation.
3. Add quantities using manual value, count, length, area, volume, or asphalt tonnage. Store location/station range, construction phase, drawing revision, calculation inputs, and evidence. Asphalt density is supplied by the engineer.
4. Attach supporting files on the Quantities page. Evidence is retained locally and hashed. Original DGN files are attachments; this version does not interrogate geometry.
5. Stage CSV or XLSX quantity exports in Imports. Inspect row errors, explicit source-ID matches, old/new quantities and deltas, then apply with a reason. Import [quantities-demo-a.csv](resources/examples/quantities-demo-a.csv) followed by [quantities-demo-b.csv](resources/examples/quantities-demo-b.csv) to try revision tracking. These sample identifiers are illustrative, not PennDOT catalog items.
6. Review recommendations. Decide whether associated scope is separately paid, incidental to a paying item, or excluded with a reason and evidence. The app does not add paid items automatically. Proprietary candidates require an applicability decision; externally required approvals must have a reference and evidence.
7. Use the independent reviewer account: accept quantities, resolve findings, accept items and costs, then sign off disciplines. An author cannot approve their own work. Edits reopen affected reviews; stale revisions or dependency fingerprints are rejected.
8. Create a release and download the ZIP: quantity/estimate XLSX, specifications/justifications DOCX, review-summary PDF, source/evidence manifest, referenced evidence files, and complete accepted JSON snapshot.

**Acceptance example · not for construction** is a fully reviewed software-verification project. Its demonstration ZIP is in `output/acceptance/review-package.zip`. Sample quantities, prices and wording are not a construction estimate.

## Supported imports and pricing

Canonical quantity columns are `item_code,description,quantity,unit,source_id,location,phase`. The first three required fields are item_code, quantity, unit. Optional JSON mapping uses canonical-to-source names, for example `{"item_code":"Pay Item","quantity":"Quantity","unit":"Unit","source_id":"Element ID"}`. Source IDs must be stable and unique for replacement. Synthetic `row:` identities cannot replace previous geometry records. Missing records remain active until the engineer explicitly reconciles their scope; absence does not establish deleted CADD geometry.

XLSX/XLSM imports read the first numbered worksheet, cached values only. Macros and formulas are never executed. Values-only CSV is preferred when cached formula values are absent. Legacy XLS must first be exported to CSV/XLSX. Original uploaded bytes and normalized rows are both preserved. Imports are limited to 10 MiB; HTTP requests to 25 MiB including base64 overhead.

The initial catalog uses the small, clean archived Section 0201 item extract. The complete archived master file has shifted fields and is not adopted as an authoritative catalog. Pricing compares exact item/unit/district and historical letting dates, removes duplicate bid identities, excludes conflicts, and reports a quantity-weighted median and spread. The archived District 06 export has bid ranks rather than named bidders; this limitation accompanies its suggestions. Engineers enter the selected price and document their reasoning. No live ECMS connection or automatic inflation assumption is enabled.

Costs can be fixed or fractional percentage allowances, non-bid costs, or contingency. Each percentage states its base and whether it is a share of the inclusive total (`base × rate / (1 − rate)`). `base_estimate` means bid items plus allowances; contingency and non-bid costs remain separately visible. Index sensitivity is a separate scenario and never alters the accepted base estimate automatically. Currency totals use Decimal arithmetic and round line extensions to cents. Excel retains amounts exceeding its numeric precision as exact text.

## Sources and applicability

See [resource-review.md](docs/resource-review.md) and `resources/manifest.json`. Nine project examples were copied byte-for-byte from local files. External/network files were not changed; network-drive discovery was unavailable. Existing Pub 408 PDFs and ECMS extracts are referenced in place.

A checksum means preserved bytes, not verified PennDOT authority. Sources start unverified. Governing Pub 408 edition, effective dates, strike-off amendments, item status, district practices, and approval requirements must be reviewed for the actual project. AI-generated context is product guidance, not a regulatory source. The specification helper produces a sourced template with engineer-completion fields; external AI generation is not connected.

The October 7, 2026 reference review adds seven supplied ORD/digital-delivery files to the manifest's `reference_files` list: six distinct references and one identical model-review guide copy. The review records cell-to-Excel reporting limits, quantity methods and units, model information levels, draft editions and the FHWA/FLH scope of the feature-definition chapter. These references are indexed for development; they are not automatically synchronized into the running application's source registry.

## Verification and development

```powershell
$psePython = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$pseNode = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
& $psePython -B -m unittest discover -s tests -v
& $pseNode --test --test-isolation=none tests/ui.test.mjs
& $pseNode --check web/app.js
```

`scripts/verify-workflow.py` exercises the actual HTTP contract, stores a demonstration project, checks independent reviews and revision invalidation, and saves a reviewed package. It intentionally creates sample work in the local database. Reports are in [verification.md](docs/verification.md), [domain-review.md](docs/domain-review.md), and [application-review.md](docs/application-review.md).

Graphify was used to explore the initial resources and refreshed for application code. Its output is local in `graphify-out`, excluded from Git. See [GRAPHIFY.md](GRAPHIFY.md). The repository's configured remote is `https://github.com/lemmomatt-alt/PSE_Tool.git`; the connected GitHub account could not read it (404). Application edits remain in the requested checkout; protected `.git` writes prevented creating a feature branch or commit in this session. No private examples, credentials, or database were published.

## Next delivery stage

The current version establishes the quantity/evidence/review/release workflow. Native ORD integration, validated AutoTAB cell/template exports, ECMS/EDMS upload formats, live catalog/Pub 408 amendment maintenance, approved pricing escalation rules, schedules, funding allocations, and construction handoff require real project samples and verified integration contracts.

SQLite is the tested local storage mode. An optional psycopg PostgreSQL adapter exists but has not been exercised against a live database. Before shared deployment, add managed identity or controlled user administration, project access boundaries, HTTPS reverse proxy and secure cookies, backups/restore verification, migrations, operational logging, and deployment/load testing. The standard-library HTTP server is intended for the local pilot. Current accounts share the project workspace according to their stored roles.
