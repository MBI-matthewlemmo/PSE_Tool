"""Behavioral checks for the read-only local-export catalog cleaner.

Run with the bundled Python; no network or Office dependency is needed.
"""

import csv
from contextlib import contextmanager
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
import uuid


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MODULE_PATH = HERE / "support" / "selection-catalog.py"
if MODULE_PATH.exists():
    spec = importlib.util.spec_from_file_location("selection_catalog", MODULE_PATH)
    catalog = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(catalog)
else:
    catalog = None


MASTER_HEADER = ["Prefix", "Prefix_Description", "Item_Code", "Item_Description",
                 "UOM", "Status", "Use_From", "Price_History_Link"]
DETAIL_HEADER = ["Prefix", "Item_Code", "Description", "UOM", "Status", "Use_From", "Use_To"]


def shifted(code="0960-0002", description='4" YELLOW HOT THERMOPLASTIC PAVEMENT MARKINGS', unit="Linear Foot"):
    return dict(zip(MASTER_HEADER, [code[:4], "Hot Thermoplastic Pavement Markings", code,
                                   "", description, unit, "Active", ""]))


def detail(code="0201-0001", unit="Lump Sum"):
    return dict(zip(DETAIL_HEADER, [code[:4], code, "CLEARING AND GRUBBING", unit,
                                   "Active", "01/01/2002", "12/31/2999"]))


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=header)
        writer.writeheader()
        writer.writerows(rows)


@contextmanager
def fixture_directory():
    # Python's Windows TemporaryDirectory uses restrictive 0700 creation;
    # ordinary directory creation keeps inherited workspace permissions.
    directory = HERE / ("catalog-test-" + uuid.uuid4().hex)
    directory.mkdir()
    try:
        yield directory
    finally:
        for path in directory.iterdir():
            path.unlink()
        directory.rmdir()


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(catalog, "catalog parser is not implemented")

    # Wrong shifted-column recovery would make these hand-checked values fail.
    def test_shifted_sign_units_are_not_description_or_status(self):
        cases = [
            ("0930-0004", "POST MOUNTED SIGNS, TYPE A", "Square Foot", "SF"),
            ("0930-0101", "STEEL S OR W BEAM POSTS", "Pound", "LB"),
            ("0930-0110", "BREAKAWAY SYSTEM REPLACEMENT", "Each", "EA"),
            ("0960-0002", '4" YELLOW HOT THERMOPLASTIC PAVEMENT MARKINGS', "Linear Foot", "LF"),
        ]
        for code, description, unit, expected in cases:
            with self.subTest(code=code):
                record, reason = catalog.parse_row(shifted(code, description, unit), "fixture.csv", 12)
                self.assertIsNone(reason)
                self.assertEqual((record["code"], record["description"], record["uom"], record["status"]),
                                 (code, description, expected, "Active"))
                self.assertEqual(record["verification"]["schema"], "master-shifted-v1")

    def test_prefix_suffix_and_code_keep_zeroes(self):
        record, reason = catalog.parse_row(detail(), "fixture.csv", 2)
        self.assertIsNone(reason)
        self.assertEqual((record["prefix"], record["suffix"], record["code"]),
                         ("0201", "0001", "0201-0001"))
        self.assertTrue(all(isinstance(record[key], str) for key in ["prefix", "suffix", "code"]))

    def test_normal_detail_uses_named_metadata(self):
        record, reason = catalog.parse_row(detail(), "Old/ECMS_0201_Items.csv", 2,
                                           {"0201": "Clearing and Grubbing"})
        self.assertIsNone(reason)
        self.assertEqual((record["description"], record["uom"], record["status"], record["prefixDescription"]),
                         ("CLEARING AND GRUBBING", "LS", "Active", "Clearing and Grubbing"))
        self.assertEqual(record["verification"]["schema"], "detail-normal-v1")

    def test_normal_master_uses_named_metadata(self):
        row = shifted("0930-0004", "POST MOUNTED SIGNS, TYPE A", "Square Foot")
        row.update(Item_Description="POST MOUNTED SIGNS, TYPE A", UOM="Square Foot", Status="Active", Use_From="01/01/2002")
        record, reason = catalog.parse_row(row, "fixture.csv", 2)
        self.assertIsNone(reason)
        self.assertEqual((record["description"], record["uom"], record["status"]),
                         ("POST MOUNTED SIGNS, TYPE A", "SF", "Active"))
        self.assertEqual(record["verification"]["schema"], "master-normal-v1")

    def test_navigation_rows_are_rejected(self):
        for code in ["Master Items", "Records 1 to 3 of 3", "Page 1 of 1", ""]:
            row = shifted()
            row["Item_Code"] = code
            record, reason = catalog.parse_row(row, "fixture.csv", 2)
            self.assertIsNone(record)
            self.assertIn(reason, ("navigation_row", "invalid_code"))

    def test_malformed_and_mismatched_codes_are_rejected(self):
        for code in ["960-0002", "0960-2", "0960-0002extra", " 0960 – 0002 "]:
            row = shifted()
            row["Item_Code"] = code
            self.assertEqual(catalog.parse_row(row, "fixture.csv", 2), (None, "invalid_code"))
        row = shifted()
        row["Prefix"] = "0930"
        self.assertEqual(catalog.parse_row(row, "fixture.csv", 2), (None, "prefix_code_mismatch"))

    def test_unknown_shift_is_not_guessed(self):
        row = shifted()
        row["Item_Description"] = "Active"
        self.assertEqual(catalog.parse_row(row, "fixture.csv", 2), (None, "unrecognized_master_layout"))
        row = shifted()
        row["Use_From"] = "Linear Foot"
        self.assertEqual(catalog.parse_row(row, "fixture.csv", 2), (None, "unrecognized_master_layout"))

    def test_unknown_header_is_rejected(self):
        row = {"Prefix": "0960", "Code": "0960-0002", "Description": "MARKING", "UOM": "LF"}
        self.assertEqual(catalog.parse_row(row, "fixture.csv", 2), (None, "unsupported_schema"))

    def test_unknown_unit_is_reviewable_and_not_inferred(self):
        for row in [detail(unit="Linear-ish Foot"), shifted(unit="Linear-ish Foot")]:
            record, reason = catalog.parse_row(row, "fixture.csv", 2)
            self.assertIsNone(reason)
            self.assertEqual(record["uom"], "Unknown")
            self.assertFalse(record["verification"]["unitKnown"])
            self.assertEqual(record["verification"]["sourceUom"], "Linear-ish Foot")
            self.assertIn("unknown_uom", record["verification"]["reviewFlags"])

    def test_exact_unit_dictionary_does_not_conflate_metric_and_us_units(self):
        for raw, expected in [("Square Foot", "SF"), ("Square Yard", "SY"), ("Square Meter", "M2"),
                              ("Meter", "M"), ("Linear Foot", "LF"), ("Ton", "TON"), ("Tonne", "TONNE")]:
            self.assertEqual(catalog.normalize_uom(raw), (expected, True))
        self.assertEqual(catalog.normalize_uom("square foot"), ("Unknown", False))

    def test_classification_is_conservative_and_project_editable(self):
        cases = [("0960-0002", "Pavement Markings"), ("0930-0004", "Signing"),
                 ("0950-0001", "Signals"), ("0910-0001", "Lighting"), ("0901-0001", "MPT"),
                 ("0867-0001", "E&S"), ("0601-0001", "Roadway & Drainage"),
                 ("1001-0001", "Unassigned"), ("0903-0001", "Unassigned"), ("1999-0001", "Unassigned")]
        for code, expected in cases:
            record, reason = catalog.parse_row(shifted(code, "DESCRIPTION", "Each"), "fixture.csv", 2)
            self.assertIsNone(reason)
            self.assertEqual(record["discipline"], expected)
            self.assertTrue(record["verification"]["projectDisciplineEditable"])

    def test_historical_activity_never_claims_current_verification(self):
        record, reason = catalog.parse_row(detail(), "fixture.csv", 2)
        self.assertIsNone(reason)
        self.assertFalse(record["verification"]["currentEcmsVerified"])
        self.assertEqual(record["verification"]["statusBasis"], "historical local export")
        self.assertIn("current_ecms_unverified", record["verification"]["reviewFlags"])

    def test_duplicate_precedence_and_source_line_are_deterministic(self):
        with fixture_directory() as directory:
            tmp = Path(directory)
            master, extra, prefixes = tmp / "master.csv", tmp / "extra.csv", tmp / "prefix.csv"
            # Multiline rejected record means accepted item starts on physical line 4.
            navigation = shifted()
            navigation["Item_Code"] = "Master Items"
            navigation["UOM"] = "Records 1 to 1\nPage 1 of 1"
            write_csv(master, MASTER_HEADER, [navigation, shifted("0201-0001", "CLEARING AND GRUBBING", "Lump Sum")])
            write_csv(extra, DETAIL_HEADER, [detail()])
            write_csv(prefixes, ["Prefix", "Description"], [{"Prefix": "0201", "Description": "Clearing and Grubbing"}])
            before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in [master, extra, prefixes]}
            records, quality = catalog.build_catalog([master, extra], prefixes, root=tmp)
            self.assertEqual(len(records), 1)
            self.assertEqual((records[0]["source"], records[0]["sourceRow"]), ("master.csv", 4))
            self.assertEqual(quality["counts"], {"inputItemRows": 3, "acceptedRows": 2, "uniqueCodes": 1,
                                                "duplicateRows": 1, "rejectedRows": 1, "conflictingDuplicateRows": 0})
            self.assertEqual(quality["duplicates"][0]["code"], "0201-0001")
            self.assertEqual({p: hashlib.sha256(p.read_bytes()).hexdigest() for p in before}, before)
            self.assertEqual(catalog.build_catalog([master, extra], prefixes, root=tmp), (records, quality))

    def test_duplicate_conflicts_are_flagged_on_kept_record(self):
        with fixture_directory() as directory:
            tmp = Path(directory)
            first, second, prefixes = tmp / "first.csv", tmp / "second.csv", tmp / "prefix.csv"
            write_csv(first, DETAIL_HEADER, [detail()])
            conflict = detail()
            conflict["UOM"] = "Each"
            write_csv(second, DETAIL_HEADER, [conflict])
            write_csv(prefixes, ["Prefix", "Description"], [])
            records, quality = catalog.build_catalog([first, second], prefixes, root=tmp)
            self.assertEqual(records[0]["uom"], "LS")
            self.assertEqual(quality["counts"]["conflictingDuplicateRows"], 1)
            self.assertIn("duplicate_metadata_conflict", records[0]["verification"]["reviewFlags"])

    def test_real_exports_have_expected_coverage_and_known_example_metadata(self):
        records, quality = catalog.build_catalog([ROOT / "Old/ECMS_Complete_Master_Items.csv",
                                                   ROOT / "Old/ECMS_0201_Items.csv"],
                                                  ROOT / "Old/ECMS_Prefix_Knowledge_Base.csv", root=ROOT)
        self.assertEqual(quality["counts"], {"inputItemRows": 13851, "acceptedRows": 12537,
                                            "uniqueCodes": 12530, "duplicateRows": 7, "rejectedRows": 1314,
                                            "conflictingDuplicateRows": 0})
        by_code = {r["code"]: r for r in records}
        self.assertEqual(len(by_code), 12530)
        for code, expected in [("0930-0004", "SF"), ("0930-0101", "LB"), ("0930-0110", "EA"), ("0960-0002", "LF")]:
            self.assertEqual(by_code[code]["uom"], expected)
        self.assertEqual(by_code["0201-0001"]["description"], "CLEARING AND GRUBBING")
        self.assertTrue(all(repr(r["prefix"]).startswith("'") and len(r["prefix"]) == 4 for r in records))
        self.assertTrue(all(not r["verification"]["currentEcmsVerified"] for r in records))
        self.assertTrue(all(r["verification"]["unitKnown"] for r in records))


if __name__ == "__main__":
    unittest.main(verbosity=2)
