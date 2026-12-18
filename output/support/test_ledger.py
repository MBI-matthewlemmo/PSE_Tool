"""Behavior checks for specification coverage, mappings, and preservation."""
import importlib.util
from pathlib import Path
import unittest

MODULE = Path(__file__).with_name("extract_ledger.py")


class LedgerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser = None
        if MODULE.exists():
            spec = importlib.util.spec_from_file_location("ledger", MODULE)
            cls.parser = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cls.parser)

    def require_parser(self):
        self.assertIsNotNone(self.parser, "Ledger extraction is not implemented")
        return self.parser

    def test_multiline_heading_excludes_division_heading(self):
        p = self.require_parser()
        pages = [{"pdf_page": 1, "text": "SECTION 500—RIGID PAVEMENTS\nSECTION 501—PLAIN OR REINFORCED\nCEMENT CONCRETE PAVEMENTS\n501.1 DESCRIPTION—Paving."}]
        sections = p.find_sections(pages)
        self.assertEqual([s["number"] for s in sections], ["501"])
        self.assertEqual(sections[0]["title"], "PLAIN OR REINFORCED CEMENT CONCRETE PAVEMENTS")

    def test_toc_keeps_wrapped_titles_and_all_sections(self):
        p = self.require_parser()
        text = "SECTION 400 – FLEXIBLE PAVEMENTS\n413\nSUPERPAVE MIXTURE DESIGN, STANDARD AND RPS\nCONSTRUCTION\n413 – 1 413 – 31\n496 ASPHALT WARRANTY 496 – 1 496 – 8"
        toc = p.parse_toc(text)
        self.assertEqual(set(toc), {"413", "496"})
        self.assertEqual(toc["413"]["printed_end"], "413 - 31")
        self.assertEqual(toc["413"]["title"], "SUPERPAVE MIXTURE DESIGN, STANDARD AND RPS CONSTRUCTION")

    def test_optional_dot_and_nested_payment_clause(self):
        p = self.require_parser()
        pages = [{"pdf_page": 1, "printed_page": "496 - 8", "body": "496.4. MEASUREMENT AND PAYMENT—\n (a) Asphalt Concrete Pavement. Square Yard\n Price includes repairs.\n 1. Warranty. No extra payment."}]
        req = p.parse_requirements({"section_id": "408-2026-IE:S496", "number": "496"}, pages)
        self.assertTrue(any(r["clause_ref"] == "496.4(a)1" for r in req))
        self.assertTrue(all("payment" in r["categories"] for r in req))
        self.assertIn("Square Yard", " ".join(r["text"] for r in req))

    def test_material_section_does_not_assume_dot_four_is_payment(self):
        p = self.require_parser()
        req = p.parse_requirements({"section_id": "408-2026-IE:S703", "number": "703"}, [{"pdf_page": 1, "printed_page": "703 - 1", "body": "703.4 MATERIAL REQUIREMENTS—\nFine aggregate shall meet Table A."}])
        self.assertNotIn("payment", req[0]["categories"])

    def test_continuation_preserves_text_and_page_references(self):
        p = self.require_parser()
        text = "X" * 40000
        req = p.parse_requirements({"section_id": "408-2026-IE:S201", "number": "201"}, [{"pdf_page": 1, "printed_page": "201 - 1", "body": "201.3 CONSTRUCTION—" + text}])
        self.assertEqual("".join(r["text"] for r in req), "201.3 CONSTRUCTION—" + text)
        self.assertTrue(all(len(r["text"]) <= 28000 for r in req))
        self.assertEqual([r["part"] for r in req], [1, 2])

    def test_mapping_does_not_rewrite_legacy_prefix(self):
        p = self.require_parser()
        item = {"code": "2201-0001", "prefix": "2201", "suffix": "0001", "description": "CLEARING AND GRUBBING", "uom": "LS", "status": "Active", "verification": {"sourceUom": "Lump Sum"}}
        mapped = p.map_items([item], [{"number": "201", "section_id": "408-2026-IE:S201", "title": "CLEARING AND GRUBBING"}], [], {}, [])
        self.assertIsNone(mapped[0]["section_id"])
        self.assertEqual(mapped[0]["code"], "2201-0001")
        self.assertEqual(mapped[0]["mapping_status"], "No direct 2026 section")

    def test_bid_identity_is_exact_and_duplicate_prices_conflict(self):
        p = self.require_parser()
        rows = [{"Item Number": "0201-0001", "Item Description": "CLEARING AND GRUBBING", "Project": "13727", "District": "06", "Let": "01/13/2022", "Quantity": "1.000", "Unit of Measure": "LS", "Bid Rank": "1", "Unit Price": "350000.0000"}]
        bids = p.normalize_bids(rows)
        self.assertEqual(bids[0]["letting_date"], "2022-01-13")
        self.assertEqual(bids[0]["district"], "06")
        self.assertEqual(bids[0]["unit_price"], 350000.0)
        self.assertEqual(len(p.normalize_bids(rows + rows)), 1)
        with self.assertRaises(ValueError):
            p.normalize_bids(rows + [{**rows[0], "Unit Price": "1"}])

    def test_nested_references_keep_all_segments_and_plural_continuations(self):
        p = self.require_parser()
        refs = p.reference_tokens("Sections 601.2(a)3.a.1 and 601.2(a)3.a.2, and Sections 960.3(b) and (c).")
        self.assertIn("601.2(a)3.a.1", refs)
        self.assertIn("960.3(c)", refs)

    def test_nested_heading_preserves_deep_source_labels(self):
        p = self.require_parser()
        rows = p.parse_requirements({"section_id": "408-2026-IE:S601", "number": "601"}, [{"pdf_page": 1, "body": "601.2 MATERIAL—\n (a) Pipes.\n 3.c.1.a. Handling. Lift with straps."}])
        self.assertIn("601.2(a)3.c.1.a", [r["clause_ref"] for r in rows])

    def test_relationship_preserves_condition_in_following_nested_clause(self):
        p = self.require_parser()
        rows = p.parse_requirements({"section_id": "408-2026-IE:S601", "number": "601"}, [{"pdf_page": 1, "body": "601.4 MEASUREMENT AND PAYMENT—\n (a) Pipe Culverts. Linear Foot\nThe unit price includes excavation.\n 1. Exception. Payment for obstructions as directed is specified in Section 110.03(c)."}])
        relationships = p.build_relationships(rows, [])
        included = next(r for r in relationships if r["relationship_type"] == "Included work")
        self.assertIn("Payment for obstructions", included["conditions_and_exceptions"])

    def test_mixed_case_heading_remains_payment(self):
        p = self.require_parser()
        rows = p.parse_requirements({"section_id": "408-2026-IE:S937", "number": "937"}, [{"pdf_page": 1, "body": "937.3 CONSTRUCTION—Install.\n937.4 MEASUREMENT AND PAYMENT (permanent barrier only)—\n (a) Delineator. Each"}])
        self.assertIn("937.4(a)", [r["clause_ref"] for r in rows if "payment" in r["categories"]])

    def test_informational_inclusion_is_not_payment_relationship(self):
        p = self.require_parser()
        rows = p.parse_requirements({"section_id": "408-2026-IE:S101", "number": "101"}, [{"pdf_page": 1, "body": "101.02 ABBREVIATIONS—The list includes meanings."}])
        self.assertEqual(p.build_relationships(rows, []), [])

    def test_dsp_roman_heading_resets_nested_locator(self):
        p = self.require_parser()
        rows = p.parse_requirements({"section_id": "408-2026-IE:DSP4", "number": None, "title": "DB"}, [{"pdf_page": 1, "body": "III. BIDDING—\n (a) Submission.\nIV. EVALUATION—\n (a) Review."}])
        self.assertIn("DSP4.IV(a)", [r["clause_ref"] for r in rows])

    def test_negated_separate_payment_is_not_positive_payment(self):
        p = self.require_parser()
        rows = p.parse_requirements({"section_id": "408-2026-IE:S629", "number": "629"}, [{"pdf_page": 1, "body": "629.4 MEASUREMENT AND PAYMENT—\n (a) Cable Barrier. Linear Foot\nNo separate payment will be made for fittings."}])
        rel = p.build_relationships(rows, [])
        self.assertNotIn("Separate payment", [r["relationship_type"] for r in rel])
        self.assertIn("No additional payment", [r["relationship_type"] for r in rel])

    def test_legal_section_citations_are_not_pub408_targets(self):
        p = self.require_parser()
        refs = p.reference_tokens("71 P.S. Section 773.101 and 49 U.S.C. Section 47123. See Section 106.03(b)3.e.2.")
        self.assertEqual(refs, ["106.03(b)3.e.2"])

    def test_wrapped_reference_does_not_replace_payment_heading(self):
        p = self.require_parser()
        rows=p.parse_requirements({"section_id":"408-2026-IE:S516","number":"516"},[{"pdf_page":1,"body":"516.4 MEASUREMENT AND PAYMENT—\n (c) Patching. Includes work specified in Section\n516.3 that is needed.\n (g) Slab Stabilization. Section 679.4(a)2 and (a)3."}])
        self.assertIn("516.4(g)",[r["clause_ref"] for r in rows if "payment" in r["categories"]])

    def test_table_reference_does_not_reset_nested_ancestry(self):
        p = self.require_parser()
        rows = p.parse_requirements({"section_id":"408-2026-IE:S489","number":"489"},[{"pdf_page":1,"body":"489.3 CONSTRUCTION—\n (h) Acceptance.\n 1.b. Replacement. As specified in Section\n489.3 Table F.\n 1.c. Removal. Remove rejected work."}])
        self.assertIn("489.3(h)1.c", [r["clause_ref"] for r in rows])

    def test_parent_qualifier_in_relationship_without_sibling_work(self):
        p = self.require_parser()
        rows = p.parse_requirements({"section_id":"408-2026-IE:S937","number":"937"},[{"pdf_page":1,"body":"937.4 MEASUREMENT AND PAYMENT (permanent barrier only)—\n (a) Delineators. The unit price includes fasteners.\n (b) Other Work. Unrelated separate work."}])
        rel = next(r for r in p.build_relationships(rows, []) if r["relationship_type"] == "Included work")
        self.assertIn("permanent barrier only", rel["conditions_and_exceptions"])
        self.assertNotIn("Unrelated separate work", rel["conditions_and_exceptions"])

    def test_separate_payment_bullet_targets_retained(self):
        p = self.require_parser()
        rows = p.parse_requirements({"section_id":"408-2026-IE:S1201","number":"1201"},[{"pdf_page":1,"body":"1201.4 MEASUREMENT AND PAYMENT—\n (d) Other Work. The following work will be paid separately:\n• Conduit as specified in Section 910.\n• Cable as specified in Section 911."}])
        rel = next(r for r in p.build_relationships(rows, []) if r["relationship_type"] == "Separate payment")
        self.assertEqual(rel["target_section_refs"], ["910", "911"])

    def test_department_no_payment_grammar(self):
        p = self.require_parser()
        rows = p.parse_requirements({"section_id":"408-2026-IE:S516","number":"516"},[{"pdf_page":1,"body":"516.4 MEASUREMENT AND PAYMENT—\n (c) Patching. The Department will not pay for insufficient anchors.\n (d) Steel. No payment will be made for unidentified steel."}])
        rel = [r for r in p.build_relationships(rows, []) if r["relationship_type"] == "No additional payment"]
        self.assertEqual(len(rel), 2)
        self.assertIn("insufficient anchors", rel[0]["conditions_and_exceptions"])

    def test_duplicate_printed_modifier_locators_are_flagged(self):
        p = self.require_parser()
        rows = p.parse_requirements({"section_id":"408-2026-IE:S545","number":"545"},[{"pdf_page":1,"body":"545.2 MATERIAL—\n (a) Concrete. Modify Section 704.1 as follows:\n (a) General. Use concrete.\n 1. Factor. Cement.\nModify Section 703.2 as follows:\n (a) Stone. Use aggregate.\n 1. Factor. Aggregate."}])
        self.assertTrue(all(r.get("locator_warning") for r in rows if r["clause_ref"] == "545.2(a)1"))

    def test_sign_posts_have_separate_payment_evidence(self):
        p = self.require_parser()
        rows = p.parse_requirements({"section_id":"408-2026-IE:S930","number":"930"},[{"pdf_page":1,"body":"930.4 MEASUREMENT AND PAYMENT—\n (a) Post Mounted Signs, Type A. Square Foot of sign\nThe unit price includes erection of posts, but not furnishing and galvanizing posts.\n (b) Steel S or W Beam Posts. Pound"}])
        rel = [r for r in p.build_relationships(rows, []) if r["relationship_type"] == "Separate payment"]
        self.assertEqual(len(rel),1)
        self.assertIn("but not furnishing and galvanizing posts",rel[0]["conditions_and_exceptions"])
        self.assertIn("Pound",rel[0]["conditions_and_exceptions"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
