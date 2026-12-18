# Quantity selection catalog verification

Task 1 of `docs/quantity-selection-plan.md` is implemented. The generated `workbooks/quantity-standard/item-catalog.json` is a root array of 12,530 unique exact-code records. `catalog-quality.json` records the full rejection list, duplicate references, counts, source hashes, unit dictionary and discipline dictionary. The cleaner opens source CSVs read-only and uses only Python's standard library.

Each record provides `prefix`, `suffix`, `code`, `description`, `uom`, `status`, `discipline`, `prefixDescription`, `source`, `sourceRow` and `verification`. Prefixes, suffixes and codes remain strings with leading zeroes. `sourceRow` is the one-based physical CSV start line; quoted multiline navigation records retain their true line accounting.

The verification object records schema, raw source unit, exact unit recognition, historical status basis, `currentEcmsVerified: false`, `projectDisciplineEditable: true` and review flags. A catalog `Active` value comes from the historical local export and does not verify current ECMS activity.

## Schema handling

The cleaner explicitly recognizes three layouts:

| Layout | Description field | Unit field | Historical status field | Recognition |
|---|---|---|---|---|
| Normal detail export | `Description` | `UOM` | `Status` | Exact seven-column detail header and recognized status |
| Normal master export | `Item_Description` | `UOM` | `Status` | Exact eight-column master header, nonblank item description and recognized status |
| Known shifted master export | `UOM` | `Status` | `Use_From` | Exact master header, empty item description and historical status in `Use_From` |

Unknown headers and shifts are rejected instead of guessed. Only four-digit prefix plus four-digit suffix keys are accepted, and prefix/code mismatches are rejected. Navigation text never becomes an item. The actual master contains 12,530 shifted valid records; the separate 0201 file contains seven normal detail records.

## Counts and coverage

| Measure | Count |
|---|---:|
| Input item CSV records | 13,851 |
| Accepted records before exact-code deduplication | 12,537 |
| Unique exact item codes | 12,530 |
| Duplicate accepted records | 7 |
| Conflicting duplicate records | 0 |
| Rejected navigation records | 1,314 |
| Catalog prefixes | 438 |
| Prefix knowledge rows / unique prefixes | 582 / 582 |
| Recognized source unit types | 29 |
| Unknown source units | 0 |
| Missing prefix descriptions | 0 |

The master is processed first, then the 0201 supplement. The first accepted exact code is retained; duplicates remain traceable in the quality file. A future conflicting description, unit or status raises a retained-record review flag and an explicit conflict entry. The seven present duplicates agree on those fields.

Units use a case-sensitive exact dictionary after trimming surrounding whitespace. There is no substring matching or unit conversion. Metric and US units, vertical units, sets, monetary units and predetermined amounts remain distinct. An unlisted source unit yields `Unknown`, retains its source spelling and requires review.

| Item code | Saved description | UOM | Source start line |
|---|---|---|---:|
| 0201-0001 | CLEARING AND GRUBBING | LS | 746 |
| 0930-0004 | POST MOUNTED SIGNS, TYPE A | SF | 459087 |
| 0930-0101 | STEEL S OR W BEAM POSTS | LB | 459088 |
| 0930-0110 | BREAKAWAY SYSTEM REPLACEMENT | EA | 459089 |
| 0960-0002 | 4" YELLOW HOT THERMOPLASTIC PAVEMENT MARKINGS | LF | 552036 |

Discipline classification uses an explicit prefix dictionary as a suggested project route. It does not infer a discipline from description substrings or alias unfamiliar prefixes. Structural, general-contract and unfamiliar families generally remain Unassigned; prefix 0505, Bridge Approach Slabs, routes to Roadway & Drainage. Every project discipline choice remains editable.

| Suggested discipline | Records |
|---|---:|
| Roadway & Drainage | 4,056 |
| E&S | 414 |
| MPT | 208 |
| Signing | 252 |
| Lighting | 251 |
| Signals | 699 |
| Pavement Markings | 664 |
| Unassigned | 5,986 |

## Tests and saved-output audit

The behavior assertions were written and run before the parser existed: all 15 failed with `catalog parser is not implemented`. After implementation, the following command completed with 15 tests, zero failures, zero errors and exit code 0:

```powershell
& 'C:\Users\matthew.lemmo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' 'workbooks\quantity-standard\selection-catalog-tests.py'
```

Checks cover hand-verified sign/marking units, leading zeroes, normal detail and master layouts, navigation and invalid code rejection, prefix mismatch, unknown schema/shift rejection, reviewable unknown units, metric/US distinctions, editable conservative disciplines, historical verification flags, deterministic duplicate precedence, duplicate conflicts, multiline physical source lines and real-export coverage. Controlled fixture source hashes remain unchanged across catalog construction.

The cleaner was then executed successfully:

```powershell
& 'C:\Users\matthew.lemmo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' 'workbooks\quantity-standard\support\selection-catalog.py'
```

An independent audit of the saved JSON checked all 12,530 descriptions, raw units, statuses, code parts and physical source lines directly against the CSV, without using the cleaner's parsing helpers. It also verified exact-code uniqueness, sorted keys, count balances, all historical/current-ECMS flags and all three source hashes. Result: PASS.

## Source fingerprints

These SHA-256 values were captured during generation and matched again in the saved-output audit:

| Local source | Bytes | SHA-256 |
|---|---:|---|
| Old/ECMS_Complete_Master_Items.csv | 11,924,645 | `8aa937abae3b702d9a6941081fc1448ed7e73802b0d95417376e73bc917fd61c` |
| Old/ECMS_0201_Items.csv | 589 | `0166ff4886e2dad9ed4c58530f434b606c7d77bc118a7f45d1fb54aa141028f1` |
| Old/ECMS_Prefix_Knowledge_Base.csv | 23,263 | `06d9c4781b0fd7121ee9642efe81f47aaa20d919d09f15c791943a4d152caed7` |

Output fingerprints:

| Output | SHA-256 |
|---|---|
| item-catalog.json | `456fbabef85fbc6ca80111ad61c79b1cd9c84bf6b6d5e6e4d027116c00e044c6` |
| catalog-quality.json | `3c239f983a278083fb86002e40d0e06afaa6301677a139dbfb8d60f3ebbced2e` |

## Limits and cleanup status

No network, native Office, workbook or Git mutation was used for this task. The catalog supplies historical metadata only. It makes no current specification, payment, rounding, price or price-justification claim. Engineers must confirm current availability, payment basis and project routing.

The initial Windows `TemporaryDirectory` test helper created two inaccessible empty fixture directories, `tmp3llgpon3` and `tmpn5dncnp9`, under `workbooks/quantity-standard`. The helper now uses ordinary inherited-permission directory creation and cleans up its fixtures successfully. Cleanup of those two original directories was not executed because automatic approval review failed with HTTP 404 for its missing API deployment. They are not catalog inputs or outputs and do not affect tests or generation; no approval route was retried or bypassed.
