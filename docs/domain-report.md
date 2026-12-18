# Domain and pricing implementation

Implemented Task 1 with Python 3.12 standard-library modules and `unittest`. No external source files or implementation-plan checkboxes were changed. All example item codes in tests are neutral fixtures, not asserted official pay items.

## Calculation interfaces

Decimal values are accepted as decimal strings, integers, `Decimal`, or finite float representations; strings are recommended to preserve source precision. Booleans, nonfinite values, unsupported dimensions, missing inputs and invalid formulas raise `ValueError`. Results use fixed decimal strings without insignificant trailing zeros. Calculation precision is 50 decimal digits; inputs are bounded to 200 significant digits and adjusted exponents of ±100. No automatic rounding to a pay precision occurs.

`calculate_quantity(method: str, inputs: dict, unit: str) -> dict` returns:

```json
{"method":"area","quantity":"120","result":"120","unit":"SY","formula":"length * width converted to output area unit","inputs":{"length":"90","width":"12","input_unit":"FT","width_unit":"FT"}}
```

`quantity` and `result` are aliases for service/UI compatibility. `inputs` stores the normalized inputs actually used, including default dimension units. Supported methods:

| Method | Required inputs | Unit behavior |
|---|---|---|
| `manual` | `quantity` (alias `value`) | Nonnegative supplied quantity; supported unit required |
| `count` | `count` (alias `quantity`) | Nonnegative whole count; output `EA` |
| `length` | `length` | `input_unit` defaults to `FT`; output `FT`, `YD`, `IN`, `M` |
| `area` | `length`, `width` | `input_unit` defaults to `FT`; `width_unit` defaults to input unit; output `SF`, `SY`, `M2` |
| `volume` | `length`, `width`, `depth` (alias `thickness`) | `depth_unit` defaults to input unit; output `CF`, `CY`, `M3` |
| `asphalt_tonnage` | `length`, `width`, `thickness` (alias `depth`), `density_lb_ft3` | `thickness_unit` defaults to `depth_unit` or `IN`; explicitly supplied positive density; output `TON` meaning US short tons |

Supported unit aliases include `LF`, `sq yd`, `FT2`, `FT3`, `each`, `short tons` and metric superscript units. Manual quantities additionally support `LS`, `HOUR`, `LB`, `KG`. Unknown units must be mapped explicitly rather than guessed. International foot/yard/inch definitions and 2,000 pounds per US short ton are used. Asphalt density is never assumed.

`evaluate_formula(expression: str, inputs: dict) -> Decimal` interprets a numeric AST only. Decimal literal tokens are recovered before evaluation to avoid AST float precision loss. Permitted operations are `+`, `-`, `*`, `/`, integer `**`, unary `+/-`, and explicit public input names. Calls, attributes, indexing, booleans, comparisons, collections and conditional expressions are rejected. Inputs are named numeric values, not units. Expression limit: 2,048 characters, 256 AST nodes, 40 nested operations; power exponents range from −100 to 100. Division by zero and excessive arithmetic results raise `ValueError`.

`calculate_allowance(base, rate, inclusive=False) -> str`: `rate` is fractional (0.10 = 10%). External allowance = `base * rate`; inclusive allowance = `base * rate / (1 - rate)`, where the allowance is the given fraction of the final inclusive amount. Inclusive rates must be less than 1. Both base and rate must be nonnegative.

`calculate_fixed_allowance(amount) -> str`: validates and preserves a nonnegative supplied fixed amount; no percentage is inferred.

`calculate_scenario(base, eligible, base_index, scenario_index) -> dict` returns decimal-string `base`, `eligible`, `base_index`, `scenario_index`, `ratio`, `adjustment`, `total`. Formula: `adjustment = eligible * (scenario_index / base_index - 1)` and `total = base + adjustment`. Indices must be positive; eligible costs must lie from zero to base total. Indices, eligible scope and contractual applicability must be supplied and reviewed independently.

Public supporting helpers: `decimal_value`, `decimal_string`, `normalize_unit`.

## CSV interfaces

`parse_quantity_csv(text: str, mapping: dict | None = None) -> dict` returns `{records, errors}`. Every accepted record has exactly these normalized fields: `item_code`, `quantity`, `unit`, `description`, `source_id`, `location`, `phase`. Required fields are item code, quantity and unit. Item codes are trimmed strings and preserve leading zeroes. Quantities are nonnegative decimal strings; correctly grouped thousands separators are accepted. Empty optional fields become empty strings; a missing source identifier becomes `row:<CSV physical line number>`.

Headers are case/space normalized with simple neutral aliases (`Qty`, `UOM`, `Item Number`). `mapping` maps canonical field names to actual source header names, for example `{"item_code":"PayID","quantity":"Qty","unit":"UOM"}`. This is an explicit adapter for actual exports; no native ORD schema is asserted. Duplicate or missing headers become row-1 errors; malformed individual rows are excluded and reported by physical line number. Blank rows are ignored. Additional columns can be present if they are declared in the header, but excess row columns are errors. UTF-8 BOM text is accepted. CSV input is bounded to 10 million characters.

`parse_bid_csv(text: str) -> list[dict]` requires headers `contract_id,bidder_id,line_id,item_code,unit,district,letting_date,quantity,unit_price`. Positive quantities/prices are decimal strings; dates use `YYYY-MM-DD`. Optional `source_id`, `description`, `location`, `phase` are retained. Invalid bid imports raise `ValueError` with a row number so incomplete pricing evidence is not silently loaded.

Source byte preservation, upload hashes and revision handling belong to persistence; these pure parsers do not mutate input files.

## Pricing interface

`suggest_price(observations: list[dict], item_code, unit, district, estimate_date) -> dict` accepts the canonical bid fields above. A comparable requires exact trimmed item code, normalized unit, exact trimmed district and a letting date on or before the estimate date. There is no automatic geographic fallback, time escalation or presumed specification equivalence.

Exact comparable identity is `[contract_id, bidder_id, line_id, item_code, unit, letting_date]`. Reimported identities are removed; different bidders remain distinct. If the same identity has conflicting district, quantity or price, every observation with that identity is excluded and an explicit error is returned. Optional source metadata differences do not create extra bids.

Return fields: `status` (`suggested` or `missing`), request fields, `suggested_price`, `spread`, `count`, `comparables`, `duplicates_removed`, `excluded_count`, `errors`, `weighting`, `basis`. Each comparable includes identity and decimal-string `weight` equal to its bid quantity. `spread` holds weighted `min,q1,median,q3,max`. Weighted quantiles use cumulative quantity; median uses the midpoint between adjacent prices when cumulative quantity is exactly half. With no valid matching evidence, `suggested_price` and `spread` are null and the missing reason is explicit. Row validation errors exclude the invalid observation without inventing identity or prices. This is an auditable statistical suggestion; estimator selection and price-basis review remain separate.

## Rules interface and schema

`evaluate_item(item: dict, project: dict, related_items: list[dict], rule_package: list[dict] | None = None) -> list[dict]` returns findings with `{key,title,severity,basis,source,required_action,details}`. Severity is `blocking` or `recommendation`. Stable keys support revision-bound persisted dispositions. Identical duplicate relationship findings merge; conflicting findings sharing a key raise `ValueError`. Evaluation does not modify items or add paid items.

Core item payload: `id,item_code,description,classification,unit,quantity,specification,justification,proprietary_decision,price_basis`. Optional `tags` is a list of strings, and `relationships` is a list of explicit target objects.

- Classifications `custom` and `modified` always emit `custom-docs`, including `missing_fields` for specification, justification or price basis and `requires_review=true`. Filling fields does not resolve this finding. The service must record an authorized reviewed disposition against the current revision.
- The built-in proprietary regex detects generic words such as proprietary, sole source, brand name, patented, exclusive supplier, and trademark symbols. These are textual candidates, not definitive applicability or official requirements. Pending candidates emit `proprietary-applicability`. Reviewed decision shape is `{"applicability":"not_applicable"|"applicable","status":"reviewed","reviewer":"reviewer-id","justification":"documented evidence"}`; applicable decisions also require nonempty specification and justification. Persistence must authorize reviewer identity, bind evidence to the current revision and prevent an item's author from self-authorizing a reviewed state.
- Explicit relationships use `{"item_code":"EXAMPLE-2","kind":"incidental","reason":"check payment scope"}` or `item_id`. Kinds: associated, related, incidental, separately_paid. Findings show already-present target IDs and require a documented included/excluded/incidental/separately-paid decision. No item insertion or automatic payment duplication occurs.
- Explicit `paving`/`asphalt` tags trigger `paving-scope` and `paving-index` recommendations. Their source is `verified=false`, their basis says unverified engineering example, and they require applicable source review. Description keywords do not manufacture associated items or item codes.

Optional rule package objects:

```json
{"key":"configured-related","type":"related","match":{"tags":["example-tag"]},"target_item_code":"EXAMPLE-2","relationship":"associated","title":"Check associated scope","basis":"Example source applicability","source":{"id":"source-1","revision":2,"verified":true},"required_action":"Record scope and payment decision"}
```

Types: `related`, `incidental`, `proprietary`, `recommendation`, `requirement`. Match criteria are explicit `item_code`, `item_codes`, `classification`, item `tags`, `project_tags`, or `description_regex`. Criteria combine with AND; a tag list matches any member. Sources are objects, default to unverified engineering examples, and `verified=true` requires an evidence id/path/URL. Marking a source verified is a caller responsibility; the engine does not authenticate it or invent an official clause. Unverified configured requirements may remain blocking holds pending applicability/source review.

Configured regex is deliberately limited to literals, escaped boundaries, character classes, alternation and anchors, with no groups, quantifiers or backreferences. Python `re` has no evaluation timeout; this bounded subset prevents configuration from introducing catastrophic repetition. Built-in regex is fixed. Invalid configurations raise `ValueError`, including malformed sources on unmatched rules.

## Verification evidence and remaining boundaries

Test-first red run: 34 tests failed because required functions were absent. After the initial implementation, all 34 passed. Further test-first cycles exposed missing fixed allowances, incomplete proprietary documents, malformed rule packages, duplicate findings and unsafe regex patterns; their fixes reached 42 passing tests.

Command:

```powershell
& 'C:/Users/matthew.lemmo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -m unittest discover -s tests -p test_domain.py -v
```

Current domain tests cover literal calculation results, units and missing inputs, formula execution rejection and resource bounds, allowance variants, eligible-only index changes, CSV source context and error isolation, weighted prices, exact identities, conflicts and explicit missing evidence, custom/proprietary review holds, explicit relationships and source labels.

Remaining integration responsibilities: enforce trusted reviewed states and independence in service authorization; preserve exact uploaded source bytes; verify actual agency applicability and specifications before adopting configured requirements; round only at documented pay/estimate presentation boundaries. This module includes no policy adoption, official item catalog, agency upload or external file writes.
