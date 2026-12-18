"""Behavioral contracts for calculations, imports, pricing and review rules."""
import importlib
import unittest
from decimal import Decimal


class APITestCase(unittest.TestCase):
    def api(self, module, name):
        try:
            return getattr(importlib.import_module(f"pse.{module}"), name)
        except (ModuleNotFoundError, AttributeError):
            self.fail(f"Required behavior is not implemented: pse.{module}.{name}")

    def quantity(self, method, inputs, unit):
        return self.api("domain", "calculate_quantity")(method, inputs, unit)

    def formula(self, expression, inputs):
        return self.api("domain", "evaluate_formula")(expression, inputs)


class DomainTests(APITestCase):
    def test_manual_quantity_preserves_decimal_precision(self):
        value = self.quantity("manual", {"quantity": "0.1234567890123456789"}, "SY")
        self.assertEqual(value["quantity"], "0.1234567890123456789")
        self.assertEqual(value["result"], value["quantity"])

    def test_length_converts_feet_to_yards(self):
        self.assertEqual(self.quantity("length", {"length": "30"}, "YD")["quantity"], "10")

    def test_area_converts_square_feet_to_square_yards(self):
        self.assertEqual(self.quantity("area", {"length": "90", "width": "12"}, "SY")["quantity"], "120")

    def test_volume_converts_depth_in_inches_to_cubic_yards(self):
        value = self.quantity("volume", {"length": "27", "width": "12", "depth": "6", "depth_unit": "IN"}, "CY")
        self.assertEqual(value["quantity"], "6")

    def test_metric_area_is_explicitly_converted(self):
        value = self.quantity("area", {"length": "1", "width": "1", "input_unit": "M"}, "M2")
        self.assertEqual(value["quantity"], "1")

    def test_count_requires_whole_nonnegative_counts(self):
        self.assertEqual(self.quantity("count", {"count": "3"}, "EA")["quantity"], "3")
        with self.assertRaises(ValueError):
            self.quantity("count", {"count": "3.5"}, "EA")

    def test_asphalt_tonnage_requires_supplied_density(self):
        inputs = {"length": "100", "width": "12", "thickness": "2", "density_lb_ft3": "150"}
        self.assertEqual(self.quantity("asphalt_tonnage", inputs, "TON")["quantity"], "15")
        with self.assertRaises(ValueError):
            self.quantity("asphalt_tonnage", {"length": "100", "width": "12", "thickness": "2"}, "TON")

    def test_quantity_rejects_missing_inputs_and_incompatible_units(self):
        cases = [("area", {"length": "10"}, "SY"), ("length", {"length": "10"}, "CY"),
                 ("manual", {"quantity": "-1"}, "EA"), ("manual", {"quantity": "NaN"}, "EA"),
                 ("manual", {"quantity": True}, "EA"), ("unknown", {}, "EA")]
        for method, inputs, unit in cases:
            with self.subTest(method=method, inputs=inputs, unit=unit), self.assertRaises(ValueError):
                self.quantity(method, inputs, unit)

    def test_formula_uses_decimal_arithmetic_with_permitted_variables(self):
        self.assertEqual(self.formula("length * width / 9 + 0.1 + 0.2", {"length": "9", "width": "2"}), Decimal("2.3"))
        self.assertEqual(self.formula("-(x - 2)**2", {"x": "4"}), Decimal("-4"))

    def test_formula_rejects_execution_access_and_missing_variables(self):
        for expression in ["__import__('os').getcwd()", "x.real", "x[0]", "sum([1])", "missing + 1", "True + 1", "1 % 2", "[1]", "x if x else 1"]:
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                self.formula(expression, {"x": "1"})

    def test_formula_rejects_arithmetic_resource_abuse(self):
        for expression in ["1 / 0", "10 ** 1000000", "10 ** (10 ** 10)", "2 ** 0.5", "1e999999", "0 ** -1"]:
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                self.formula(expression, {})

    def test_allowance_supports_external_and_inclusive_percentage(self):
        fn = self.api("domain", "calculate_allowance")
        self.assertEqual(fn("1000", "0.1"), "100")
        self.assertEqual(fn("900", "0.1", inclusive=True), "100")
        self.assertEqual(fn("1000", "0"), "0")

    def test_fixed_allowance_validates_without_percentage_calculation(self):
        fn = self.api("domain", "calculate_fixed_allowance")
        self.assertEqual(fn("1500.00"), "1500")
        with self.assertRaises(ValueError):
            fn("-1")

    def test_allowance_and_scenario_reject_invalid_inputs(self):
        allowance = self.api("domain", "calculate_allowance")
        for base, rate in [("-1", ".1"), ("100", "-0.1"), ("100", "1"), ("100", "NaN")]:
            with self.subTest(base=base, rate=rate), self.assertRaises(ValueError):
                allowance(base, rate, inclusive=True)
        scenario = self.api("domain", "calculate_scenario")
        for args in [("100", "101", "100", "110"), ("100", "20", "0", "110"), ("100", "20", "100", "-1")]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                scenario(*args)

    def test_scenario_changes_only_eligible_costs(self):
        result = self.api("domain", "calculate_scenario")("1000", "200", "100", "110")
        self.assertEqual(result["adjustment"], "20")
        self.assertEqual(result["total"], "1020")
        self.assertEqual(result["ratio"], "1.1")


class ImportTests(APITestCase):
    def test_quantity_csv_normalizes_fields_and_preserves_source_context(self):
        fn = self.api("imports", "parse_quantity_csv")
        result = fn('\ufeffItem Code,Quantity,Unit,Description,Source ID,Location,Phase\n0012-0001,"1,200.50",sq yd,Paving,ord-row-17,Sta 0+00,Stage 1\n')
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["records"][0], {"item_code": "0012-0001", "quantity": "1200.5", "unit": "SY", "description": "Paving", "source_id": "ord-row-17", "location": "Sta 0+00", "phase": "Stage 1"})

    def test_quantity_csv_mapping_and_row_errors_keep_valid_rows(self):
        fn = self.api("imports", "parse_quantity_csv")
        result = fn('PayID,Qty,UOM\n0012,5,each\n0013,NaN,each\n0014,-1,each\n', {"item_code": "PayID", "quantity": "Qty", "unit": "UOM"})
        self.assertEqual([row["item_code"] for row in result["records"]], ["0012"])
        self.assertEqual([error["row"] for error in result["errors"]], [3, 4])
        self.assertEqual(result["records"][0]["source_id"], "row:2")

    def test_quantity_csv_missing_headers_reports_import_error(self):
        result = self.api("imports", "parse_quantity_csv")("item_code,description\n0012,paving\n")
        self.assertEqual(result["records"], [])
        self.assertTrue(result["errors"])

    def test_quantity_csv_rejects_extra_columns_and_duplicate_header(self):
        fn = self.api("imports", "parse_quantity_csv")
        result = fn("item_code,quantity,unit\n0012,10,EA,unexpected\n")
        self.assertEqual(result["records"], [])
        self.assertTrue(result["errors"])
        result = fn("item_code,quantity,quantity,unit\n0012,10,20,EA\n")
        self.assertEqual(result["records"], [])
        self.assertTrue(result["errors"])

    def test_bid_csv_preserves_comparable_identity_and_numeric_strings(self):
        rows = self.api("imports", "parse_bid_csv")('contract_id,bidder_id,line_id,item_code,unit,district,letting_date,quantity,unit_price\nC1,B1,L1,0012,TON,05,2025-10-01,100,72.25\n')
        self.assertEqual(rows[0]["contract_id"], "C1")
        self.assertEqual(rows[0]["item_code"], "0012")
        self.assertEqual(rows[0]["unit_price"], "72.25")

    def test_bid_csv_invalid_price_or_identity_raises_value_error(self):
        fn = self.api("imports", "parse_bid_csv")
        for text in ['item_code,unit,unit_price\n0012,TON,10\n', 'contract_id,bidder_id,line_id,item_code,unit,district,letting_date,quantity,unit_price\nC1,B1,L1,0012,TON,05,2025-10-01,100,-1\n']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                fn(text)


class PricingTests(APITestCase):
    def observations(self):
        return [
            {"contract_id": "C1", "bidder_id": "B1", "line_id": "L1", "item_code": "0012", "unit": "TON", "district": "05", "letting_date": "2025-10-01", "quantity": "10", "unit_price": "10"},
            {"contract_id": "C2", "bidder_id": "B1", "line_id": "L1", "item_code": "0012", "unit": "TON", "district": "05", "letting_date": "2025-10-01", "quantity": "100", "unit_price": "20"},
            {"contract_id": "C3", "bidder_id": "B1", "line_id": "L1", "item_code": "0012", "unit": "TON", "district": "05", "letting_date": "2025-10-01", "quantity": "10", "unit_price": "100"},
        ]

    def suggest(self, rows, code="0012", unit="TON", district="05", date="2026-10-01"):
        return self.api("pricing", "suggest_price")(rows, code, unit, district, date)

    def test_bid_suggestion_uses_quantity_weighted_median_and_spread(self):
        result = self.suggest(self.observations())
        self.assertEqual(result["suggested_price"], "20")
        self.assertEqual(result["spread"], {"min": "10", "q1": "20", "median": "20", "q3": "20", "max": "100"})
        self.assertEqual(result["count"], 3)
        self.assertEqual(len(result["comparables"]), 3)

    def test_weighted_median_midpoint_at_equal_halves(self):
        rows = self.observations()
        rows = [rows[0], {**rows[1], "quantity": "10"}]
        self.assertEqual(self.suggest(rows)["suggested_price"], "15")

    def test_exact_bid_identity_removes_reimports_but_keeps_other_bidders(self):
        rows = self.observations()
        rows.append(dict(rows[0]))
        rows.append({**rows[0], "bidder_id": "B2"})
        result = self.suggest(rows)
        self.assertEqual(result["count"], 4)
        self.assertEqual(result["duplicates_removed"], 1)
        self.assertEqual(result["comparables"][0]["identity"], ["C1", "B1", "L1", "0012", "TON", "2025-10-01"])

    def test_conflicting_duplicate_identity_is_excluded_and_reported(self):
        rows = self.observations()
        rows.append({**rows[0], "unit_price": "999"})
        result = self.suggest(rows)
        self.assertEqual(result["count"], 2)
        self.assertTrue(result["errors"])

    def test_duplicate_bid_report_identifies_every_source_copy_without_extra_weight(self):
        original = {**self.observations()[0], "source_id": "import-A:row-2", "location": "Station A"}
        rows = [original, {**original, "source_id": "import-B:row-9", "location": "Station B"},
                {key: value for key, value in original.items() if key != "source_id"}]
        result = self.suggest(rows)
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["comparables"][0]["weight"], "10")
        self.assertEqual(result["suggested_price"], "10")
        self.assertEqual(result["duplicates_removed"], 2)
        duplicates = result.get("duplicates", [])
        self.assertEqual(len(duplicates), 1)
        self.assertEqual(duplicates[0]["identity"], ["C1", "B1", "L1", "0012", "TON", "2025-10-01"])
        self.assertFalse(duplicates[0]["conflicted"])
        observations = duplicates[0]["observations"]
        self.assertEqual([row["row"] for row in observations], [1, 2, 3])
        self.assertEqual([row.get("source_id") for row in observations], ["import-A:row-2", "import-B:row-9", None])
        self.assertEqual([row["location"] for row in observations], ["Station A", "Station B", "Station A"])
        self.assertNotIn("row", original)

    def test_conflicting_bid_report_retains_original_and_all_conflicting_sources(self):
        original = {**self.observations()[0], "source_id": "import-A:row-2"}
        result = self.suggest([original, {**original, "source_id": "import-B:row-9", "unit_price": "999"},
                               {**original, "source_id": "import-C:row-4", "quantity": "20"}])
        self.assertEqual(result["status"], "missing")
        self.assertEqual(result["comparables"], [])
        duplicates = result.get("duplicates", [])
        self.assertEqual(len(duplicates), 1)
        self.assertTrue(duplicates[0]["conflicted"])
        observations = duplicates[0]["observations"]
        self.assertEqual([row["source_id"] for row in observations], ["import-A:row-2", "import-B:row-9", "import-C:row-4"])
        self.assertEqual([row["unit_price"] for row in observations], ["10", "999", "10"])
        self.assertEqual([row["quantity"] for row in observations], ["10", "10", "20"])

    def test_comparables_match_exact_code_unit_district_and_prior_date(self):
        rows = self.observations()
        rows.extend([{**rows[0], "contract_id": "wrong-item", "item_code": "0013"},
                     {**rows[0], "contract_id": "wrong-unit", "unit": "SY"},
                     {**rows[0], "contract_id": "wrong-district", "district": "06"},
                     {**rows[0], "contract_id": "future", "letting_date": "2027-01-01"}])
        result = self.suggest(rows)
        self.assertEqual(result["count"], 3)
        self.assertEqual(result["excluded_count"], 4)

    def test_price_missing_is_explicit_and_requires_no_invented_value(self):
        result = self.suggest([])
        self.assertEqual(result["status"], "missing")
        self.assertIsNone(result["suggested_price"])
        self.assertIsNone(result["spread"])

    def test_invalid_observation_does_not_become_a_comparable(self):
        rows = self.observations()
        rows.extend([{**rows[0], "contract_id": "invalid", "quantity": "0"}, {"item_code": "0012", "unit": "TON", "unit_price": "5"}])
        result = self.suggest(rows)
        self.assertEqual(result["count"], 3)
        self.assertEqual(len(result["errors"]), 2)


class RulesTests(APITestCase):
    def item(self, **changes):
        return {"id": "item-1", "item_code": "EXAMPLE-1", "description": "Example pay item", "classification": "standard", "unit": "EA", "quantity": "1", "specification": "Example attached specification", "justification": "Example justification", "proprietary_decision": {}, "price_basis": "Example estimate basis", **changes}

    def evaluate(self, item, project=None, related=None, package=None):
        return self.api("rules", "evaluate_item")(item, project or {}, related or [], package)

    def test_custom_and_modified_require_independent_document_review(self):
        for classification in ["custom", "modified"]:
            results = self.evaluate(self.item(classification=classification, specification="", justification=""))
            docs = next(finding for finding in results if finding["key"] == "custom-docs")
            self.assertEqual(docs["severity"], "blocking")
            self.assertIn("specification", docs["details"]["missing_fields"])
            self.assertIn("justification", docs["details"]["missing_fields"])
            self.assertFalse(docs["source"]["verified"])

    def test_complete_custom_documents_still_need_review_disposition(self):
        docs = next(finding for finding in self.evaluate(self.item(classification="custom")) if finding["key"] == "custom-docs")
        self.assertEqual(docs["severity"], "blocking")
        self.assertEqual(docs["details"]["missing_fields"], [])
        self.assertTrue(docs["details"]["requires_review"])

    def test_proprietary_candidate_requires_reviewed_applicability(self):
        item = self.item(description="Proprietary device; sole source")
        findings = self.evaluate(item)
        candidate = next(f for f in findings if f["key"] == "proprietary-applicability")
        self.assertEqual(candidate["severity"], "blocking")
        self.assertTrue(candidate["details"]["matches"])
        item["proprietary_decision"] = {"applicability": "not_applicable", "status": "reviewed", "justification": "False candidate documented", "reviewer": "reviewer-1"}
        reviewed = self.evaluate(item)
        self.assertFalse(any(f["severity"] == "blocking" for f in reviewed))

    def test_unreviewed_proprietary_decision_does_not_clear_candidate(self):
        item = self.item(description="Proprietary product", proprietary_decision={"applicability": "not_applicable", "justification": "No"})
        finding = next(f for f in self.evaluate(item) if f["key"] == "proprietary-applicability")
        self.assertEqual(finding["severity"], "blocking")

    def test_proprietary_review_requires_nonempty_textual_decision_evidence(self):
        package = [{"key": "configured-proprietary", "type": "proprietary", "match": {"item_code": "EXAMPLE-1"}}]
        for applicability in ["not_applicable", "applicable"]:
            for justification in [None, {}, [], True, 1, "", " \t\n"]:
                with self.subTest(applicability=applicability, justification=justification):
                    decision = {"applicability": applicability, "status": "reviewed", "reviewer": "reviewer-1", "justification": justification}
                    findings = self.evaluate(self.item(description="Proprietary device", proprietary_decision=decision), package=package)
                    self.assertEqual({finding["key"] for finding in findings if finding["severity"] == "blocking"},
                                     {"proprietary-applicability", "configured-proprietary"})

    def test_incomplete_applicable_proprietary_evidence_remains_blocking(self):
        decision = {"applicability": "applicable", "status": "reviewed", "reviewer": "reviewer-1", "justification": "Applicable documented"}
        item = self.item(description="Proprietary product", specification=" ", proprietary_decision=decision)
        self.assertTrue(any(f["severity"] == "blocking" for f in self.evaluate(item)))

    def test_configured_missing_source_does_not_claim_verification(self):
        package = [{"key": "unverified", "type": "requirement", "match": {"item_code": "EXAMPLE-1"}, "basis": "Check applicability"}]
        finding = self.evaluate(self.item(), package=package)[0]
        self.assertFalse(finding["source"]["verified"])
        self.assertIn("unverified", finding["basis"].lower())

    def test_relationship_keys_are_unique_when_explicit_input_repeats(self):
        item = self.item(relationships=[{"item_code": "EXAMPLE-2", "kind": "incidental"}, {"item_code": "EXAMPLE-2", "kind": "incidental"}])
        findings = self.evaluate(item)
        self.assertEqual(len(findings), 1)

    def test_relationships_to_distinct_same_code_items_retain_separate_findings(self):
        item = self.item(relationships=[{"item_id": "item-2", "item_code": "EXAMPLE-2", "kind": "incidental"},
                                        {"item_id": "item-3", "item_code": "EXAMPLE-2", "kind": "incidental"}])
        related = [self.item(id="item-2", item_code="EXAMPLE-2"), self.item(id="item-3", item_code="EXAMPLE-2")]
        try:
            findings = self.evaluate(item, related=related)
        except ValueError as exc:
            self.fail(f"Distinct target items must not collide: {exc}")
        self.assertEqual({finding["key"] for finding in findings}, {"related:incidental:item-2", "related:incidental:item-3"})
        self.assertEqual([finding["details"]["matching_item_ids"] for finding in findings], [["item-2"], ["item-3"]])

    def test_invalid_configuration_is_rejected_before_match_filtering(self):
        package = [{"key": "bad-source", "type": "requirement", "match": {"item_code": "EXAMPLE-OTHER"}, "source": "bad source"}]
        with self.assertRaises(ValueError):
            self.evaluate(self.item(), package=package)

    def test_relationship_recommends_scope_decision_without_creating_paid_duplicate(self):
        item = self.item(relationships=[{"item_code": "EXAMPLE-2", "kind": "incidental", "reason": "Confirm included work"}])
        related = [self.item(id="item-2", item_code="EXAMPLE-2")]
        result = self.evaluate(item, related=related)
        finding = next(f for f in result if f["key"].startswith("related:"))
        self.assertEqual(finding["severity"], "recommendation")
        self.assertTrue(finding["details"]["already_present"])
        self.assertEqual(finding["details"]["decision"], "review_required")
        self.assertEqual(len(related), 1)

    def test_paving_tag_has_unverified_scope_and_index_advice(self):
        findings = self.evaluate(self.item(tags=["paving"]))
        for key in ["paving-scope", "paving-index"]:
            finding = next(f for f in findings if f["key"] == key)
            self.assertEqual(finding["severity"], "recommendation")
            self.assertFalse(finding["source"]["verified"])
            self.assertIn("unverified", finding["basis"].lower())

    def test_configuration_matches_explicit_tags_and_retains_evidence(self):
        package = [{"key": "configured-related", "type": "related", "match": {"tags": ["example-tag"]}, "target_item_code": "EXAMPLE-2", "relationship": "associated", "title": "Check associated scope", "basis": "Example configuration", "source": {"id": "source-1", "verified": True, "revision": 2}, "required_action": "Record included, excluded, incidental or separately paid decision"}]
        self.assertEqual(self.evaluate(self.item(), package=package), [])
        findings = self.evaluate(self.item(tags=["example-tag"]), package=package)
        self.assertEqual(findings[0]["key"], "configured-related")
        self.assertTrue(findings[0]["source"]["verified"])

    def test_invalid_configured_regex_raises_domain_validation_error(self):
        package = [{"key": "bad", "type": "proprietary", "match": {"description_regex": "["}}]
        with self.assertRaises(ValueError):
            self.evaluate(self.item(), package=package)

    def test_configured_regex_rejects_unbounded_and_grouped_repetition(self):
        for pattern in ["(a+)+$", "a*a*a*a*a*b", "(?=brand)", "(brand)\\1"]:
            package = [{"key": "unsafe", "type": "proprietary", "match": {"description_regex": pattern}}]
            with self.subTest(pattern=pattern), self.assertRaises(ValueError):
                self.evaluate(self.item(), package=package)

    def test_configured_regex_supports_linear_literal_candidates(self):
        package = [{"key": "brand-check", "type": "proprietary", "match": {"description_regex": r"\bAcme\b|Brand-[AB]"}}]
        finding = self.evaluate(self.item(description="Example Acme device"), package=package)[0]
        self.assertEqual(finding["key"], "brand-check")
        self.assertTrue(finding["details"]["candidate_only"])


if __name__ == "__main__":
    unittest.main()
