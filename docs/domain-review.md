# Independent domain review

Reviewed `pse/domain.py`, `pse/rules.py`, `pse/pricing.py`, `pse/imports.py`, `tests/test_domain.py`, and the implementation/domain reports. The initial review did not change implementation files. A follow-up request authorized focused fixes in `pse/rules.py`, `pse/pricing.py`, and regression tests in `tests/test_domain.py`; all three findings below are resolved. No archived programs were inspected or executed.

Verification: the initial bundled Python run with `-B -m unittest discover -s tests -p test_domain.py` passed all 42 original tests. Read-only Python probes reproduced the findings below. Four added regression tests failed before implementation changes, exposing missing duplicate reports, invalid evidence clearing holds, and target-key collisions. The same full command now passes all 46 tests.

## Findings

### Resolved [P2]: Empty proprietary decision evidence cleared the candidate hold

Original location: `pse/rules.py:88-90`; fix: `pse/rules.py:88-89`.

`supported` converts decision justification to a string before checking whether evidence exists. An explicitly supplied `None`, `{}`, or `[]` becomes the nonempty string `"None"`, `"{}"`, or `"[]"`. Consequently, an item whose description contains `Proprietary device` produces no finding when its decision is `{"applicability":"not_applicable","status":"reviewed","reviewer":"reviewer-1","justification":null}`. The contract requires documented evidence for a reviewed false-positive disposition; null evidence must preserve the hold. Require a nonempty textual justification rather than stringifying arbitrary values. Reviewer authorization remains a separate caller responsibility.

Resolution: a reviewed decision now requires a nonempty string justification. Nulls, containers, booleans, numbers, and whitespace-only strings retain both built-in and configured proprietary holds for applicable and not-applicable decisions. Existing valid textual decisions still pass.

### Resolved [P2]: Deduplication removed the provenance needed to identify discarded observations

Original location: `pse/pricing.py:70-76`; fixes: `pse/pricing.py:70` and `pse/pricing.py:94-95`.

Two observations with the same canonical bid identity and numeric values but distinct `source_id` values (`import-A:row-2` and `import-B:row-9`) correctly contribute one weight. However, the result retains only `import-A:row-2`, sets `duplicates_removed` to `1`, and provides no duplicate identity/source/row detail. A suggestion cannot identify which source observation was discarded or trace all contributing source copies. Conflicting duplicates likewise omit the first observation's source reference from the error. Keep the cohort deduplicated while returning an explicit duplicate/conflict provenance list or the complete source references on the retained identity. This finding concerns the auditable suggestion output; preservation of uploaded source bytes belongs to persistence.

Resolution: `suggest_price` now returns `duplicates`, a deterministic list of `{identity, conflicted, observations}` groups. Each group contains every normalized source observation, including the original, with its one-based input row and any supplied source ID, description, location, and phase. Conflicting values remain visible and exclude the identity from the cohort. Identical source copies continue to contribute only one quantity weight. Input records are not modified.

### Resolved [P2]: Relationships to distinct items sharing a pay code generated conflicting keys

Original location: `pse/rules.py:110-111` (collision rejected at `207-208`); fix: `pse/rules.py:112-113`.

The relationship matcher honors `item_id`, but the generated finding key prefers `item_code`. Two valid relationships such as `{"item_id":"i2","item_code":"EXAMPLE-2","kind":"incidental"}` and `{"item_id":"i3","item_code":"EXAMPLE-2","kind":"incidental"}` both become `related:incidental:EXAMPLE-2`; their distinct matching IDs cause `evaluate_item` to raise `ValueError("Conflicting findings share key: related:incidental:EXAMPLE-2")`. Separate phase/location rows can legitimately share a pay code, so documenting both targets must not prevent evaluation of the item. Derive the key from the target item ID when supplied, while preserving code-level keys for code-only relationships.

Resolution: generated keys now use the explicit target item ID when present. Distinct targets sharing a pay code produce separate findings with their own matching item IDs. Code-only relationship keys and human-readable pay-code titles are preserved.

## Other observations

Built-in and unverified configured findings retain explicit workflow/engineering labels and do not assert PennDOT clauses or automatically add paid items. Exact item/unit/district/date selection and distinct-bidder weighting were consistent with the documented cohort. Quantity and allowance calculations use the documented 50-digit Decimal context; no substantive issue at ordinary estimate magnitudes was found. These observations do not certify actual agency applicability, which still requires reviewed project sources.
