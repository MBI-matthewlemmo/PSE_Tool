# Task 1 review package

Git base: 90249eaf838d710bf4ec7cd3845abc86182cc3f4. These are new, uncommitted files. Generated JSON is inspected at its actual path rather than expanded into the package.

## New file: workbooks/quantity-standard/support/selection-catalog.py

```python
"""Clean the local ECMS item exports into a traceable selection catalog.

Only the explicitly named source schemas are recognized. Source files are
opened read-only. Codes are strings; unit normalization is a case-sensitive
dictionary lookup after surrounding whitespace is removed, never a payment
rule or dimensional inference. Historical export status does not verify
current ECMS availability, specifications, price, or a project's payment basis.
"""

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re


MASTER_FIELDS = frozenset({"Prefix", "Prefix_Description", "Item_Code", "Item_Description",
                           "UOM", "Status", "Use_From", "Price_History_Link"})
DETAIL_FIELDS = frozenset({"Prefix", "Item_Code", "Description", "UOM", "Status", "Use_From", "Use_To"})
PREFIX_FIELDS = frozenset({"Prefix", "Description"})
CODE_PATTERN = re.compile(r"[0-9]{4}-[0-9]{4}")
PREFIX_PATTERN = re.compile(r"[0-9]{4}")
NAVIGATION_PATTERN = re.compile(r"(?:Master Items|Records\b.*|Page\b.*)", re.IGNORECASE | re.DOTALL)
SOURCE_STATUSES = frozenset({"Active", "Inactive"})

# Deliberately exact. Distinct metric, vertical, count and monetary units stay
# distinct. These abbreviations display source units; they do not convert them.
UOM_MAP = {
    "Each": "EA", "Square Yard": "SY", "Linear Foot": "LF", "Square Meter": "M2",
    "Meter": "M", "Lump Sum": "LS", "Tonne": "TONNE", "Ton": "TON",
    "Cubic Yard": "CY", "Pound": "LB", "Square Foot": "SF", "Dollar": "USD",
    "Set": "SET", "Cubic Meter": "M3", "Gallon": "GAL", "Hour": "HR",
    "Vertical Foot": "VFT", "Liter": "L", "Vertical Meter": "VM", "Day": "DAY",
    "Cubic Foot": "CF", "1000 Gallons": "1000 GAL", "Kilogram": "KG",
    "Predetermined Amt": "PREDETERMINED AMT", "Call": "CALL", "Bag": "BAG",
    "1000 Liters": "1000 L", "Hectare": "HA", "Acre": "AC",
    # Abbreviations are accepted only as their own explicitly listed spellings.
    "EA": "EA", "SY": "SY", "LF": "LF", "M2": "M2", "M": "M", "LS": "LS",
    "TONNE": "TONNE", "TON": "TON", "CY": "CY", "LB": "LB", "SF": "SF",
    "USD": "USD", "SET": "SET", "M3": "M3", "GAL": "GAL", "HR": "HR",
    "VFT": "VFT", "L": "L", "VM": "VM", "DAY": "DAY", "CF": "CF",
    "1000 GAL": "1000 GAL", "KG": "KG", "PREDETERMINED AMT": "PREDETERMINED AMT",
    "CALL": "CALL", "BAG": "BAG", "1000 L": "1000 L", "HA": "HA", "AC": "AC",
}

# Suggested project routing only. Structural, bridge, general-contract and
# unfamiliar prefixes remain Unassigned. Project item discipline is editable.
DISCIPLINE_PREFIXES = {
    "Pavement Markings": "0960 0961 0962 0963 0964 0965 0966".split(),
    "Signing": "0930 0931 0932 0933 0934 0935 0936 0937 0938 0939 0940 0941 0942 0943 0944 0945 0946 0948 0970 0971 0972 0973 0974 0975 0976".split(),
    "Signals": "0950 0951 0952 0953 0954 0955 0956 0957 0958".split(),
    "Lighting": "0910 0920".split(),
    "MPT": "0901 0627 0628 0696 0697".split(),
    "E&S": "0802 0803 0804 0805 0806 0808 0809 0810 0811 0845 0849 0850 0851 0852 0853 0854 0855 0856 0857 0858 0859 0860 0861 0862 0864 0865 0866 0867 0868 0870 0871 0872 0873 0874 0875".split(),
    "Roadway & Drainage": (
        "0201 0202 0203 0204 0205 0206 0207 0208 0212 0214 0219 0220 0221 0222 "
        "0301 0303 0310 0312 0313 0314 0316 0323 0341 0342 0344 0350 0360 "
        "0404 0405 0410 0412 0413 0419 0420 0450 0460 0461 0466 0467 0469 0470 0471 0472 0473 "
        "0480 0481 0482 0483 0489 0490 0491 0492 0496 "
        "0501 0502 0503 0504 0505 0506 0507 0509 0510 0511 0512 0513 0514 0515 0516 0517 "
        "0518 0519 0520 0521 0525 0526 0527 0528 0529 0530 0540 0541 0545 0548 0590 0591 "
        "0601 0602 0603 0604 0605 0606 0607 0610 0612 0613 0615 0616 0617 0618 "
        "0619 0620 0621 0623 0624 0629 0630 0633 0634 0636 0640 0641 "
        "0651 0653 0654 0656 0657 0658 0659 0660 0667 0668 0670 0673 0674 0675 0676 0677 0678 "
        "0679 0681 0692 0695 0703"
    ).split(),
}
DISCIPLINE_MAP = {prefix: discipline for discipline, prefixes in DISCIPLINE_PREFIXES.items()
                  for prefix in prefixes}


def normalize_uom(raw):
    """Return display abbreviation and exact-lookup confidence without conversion."""
    value = raw.strip() if isinstance(raw, str) else ""
    return (UOM_MAP[value], True) if value in UOM_MAP else ("Unknown", False)


def parse_row(row, source, source_row, prefix_descriptions=None):
    """Return (record, None) or (None, rejection_reason) for one CSV record."""
    fields = frozenset(row)
    if fields not in (MASTER_FIELDS, DETAIL_FIELDS):
        return None, "unsupported_schema"
    if any(not isinstance(value, str) for value in row.values()):
        return None, "malformed_csv_row"
    values = {key: value.strip() for key, value in row.items()}
    code = values["Item_Code"]
    if NAVIGATION_PATTERN.fullmatch(code):
        return None, "navigation_row"
    if not CODE_PATTERN.fullmatch(code):
        return None, "invalid_code"
    prefix, suffix = code.split("-")
    if values["Prefix"] != prefix:
        return None, "prefix_code_mismatch"

    if fields == DETAIL_FIELDS:
        if values["Status"] not in SOURCE_STATUSES:
            return None, "unrecognized_detail_layout"
        description, source_uom, status = values["Description"], values["UOM"], values["Status"]
        schema = "detail-normal-v1"
    elif values["Item_Description"] and values["Status"] in SOURCE_STATUSES:
        description, source_uom, status = values["Item_Description"], values["UOM"], values["Status"]
        schema = "master-normal-v1"
    elif not values["Item_Description"] and values["Use_From"] in SOURCE_STATUSES and values["Status"] not in SOURCE_STATUSES:
        # Known export defect: UOM contains description, Status contains UOM,
        # Use_From contains historical activity. No other shift is guessed.
        description, source_uom, status = values["UOM"], values["Status"], values["Use_From"]
        schema = "master-shifted-v1"
    else:
        return None, "unrecognized_master_layout"
    if not description:
        return None, "missing_description"

    uom, unit_known = normalize_uom(source_uom)
    discipline = DISCIPLINE_MAP.get(prefix, "Unassigned")
    prefix_description = values.get("Prefix_Description", "") or (prefix_descriptions or {}).get(prefix, "")
    flags = ["current_ecms_unverified", "project_discipline_requires_confirmation"]
    if not unit_known:
        flags.append("unknown_uom")
    if discipline == "Unassigned":
        flags.append("unassigned_discipline")
    if not prefix_description:
        flags.append("missing_prefix_description")
    return {
        "prefix": prefix, "suffix": suffix, "code": code, "description": description,
        "uom": uom, "status": status, "discipline": discipline,
        "prefixDescription": prefix_description, "source": str(source), "sourceRow": source_row,
        "verification": {
            "schema": schema, "sourceUom": source_uom, "unitKnown": unit_known,
            "statusBasis": "historical local export", "currentEcmsVerified": False,
            "projectDisciplineEditable": True, "reviewFlags": flags,
        },
    }, None


def source_label(path, root):
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def csv_rows(path):
    """Yield header, physical CSV start line and row; multiline records stay intact."""
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        header = reader.fieldnames or []
        previous_end = reader.line_num
        for row in reader:
            start = previous_end + 1
            previous_end = reader.line_num
            yield header, start, row


def build_catalog(item_sources, prefix_source, root=None):
    """Return unique exact-code records and reproducible source/quality evidence.

    Source order, then physical record order, defines duplicate precedence.
    The local master is passed first by the CLI. Conflicting metadata never
    silently replaces the retained record; quality and its review flags record it.
    """
    root = Path(root) if root is not None else Path(__file__).resolve().parents[3]
    prefix_source = Path(prefix_source)
    prefix_descriptions = {}
    prefix_rejections = []
    prefix_duplicates = []
    prefix_rows = 0
    for header, source_row, row in csv_rows(prefix_source):
        prefix_rows += 1
        if frozenset(header) != PREFIX_FIELDS or any(not isinstance(v, str) for v in row.values()):
            prefix_rejections.append({"sourceRow": source_row, "reason": "unsupported_prefix_schema"})
            continue
        prefix, description = row["Prefix"].strip(), row["Description"].strip()
        if not PREFIX_PATTERN.fullmatch(prefix) or not description:
            prefix_rejections.append({"sourceRow": source_row, "reason": "invalid_prefix_metadata"})
            continue
        if prefix in prefix_descriptions:
            prefix_duplicates.append({"sourceRow": source_row, "prefix": prefix,
                                      "conflict": prefix_descriptions[prefix] != description})
        else:
            prefix_descriptions[prefix] = description

    source_paths = [Path(path) for path in item_sources]
    sources = []
    for path in [*source_paths, prefix_source]:
        sources.append({"path": source_label(path, root), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                        "bytes": path.stat().st_size, "encoding": "utf-8-sig",
                        "role": "prefix metadata" if path == prefix_source else "item records"})
    retained = {}
    rejected, duplicates = [], []
    schema_counts, per_source = Counter(), {}
    counts = {"inputItemRows": 0, "acceptedRows": 0, "uniqueCodes": 0, "duplicateRows": 0,
              "rejectedRows": 0, "conflictingDuplicateRows": 0}
    comparison_fields = ("description", "uom", "status")
    for path in source_paths:
        label = source_label(path, root)
        stats = {"inputRows": 0, "acceptedRows": 0, "rejectedRows": 0, "duplicateRows": 0}
        for header, source_row, row in csv_rows(path):
            counts["inputItemRows"] += 1
            stats["inputRows"] += 1
            record, reason = parse_row(row, label, source_row, prefix_descriptions)
            if reason:
                counts["rejectedRows"] += 1
                stats["rejectedRows"] += 1
                candidate = row.get("Item_Code", "")
                rejected.append({"source": label, "sourceRow": source_row, "reason": reason,
                                 "candidateCode": candidate.strip()[:200] if isinstance(candidate, str) else ""})
                continue
            counts["acceptedRows"] += 1
            stats["acceptedRows"] += 1
            schema_counts[record["verification"]["schema"]] += 1
            code = record["code"]
            if code in retained:
                counts["duplicateRows"] += 1
                stats["duplicateRows"] += 1
                prior = retained[code]
                conflicts = [key for key in comparison_fields if record[key] != prior[key]]
                if record["verification"]["sourceUom"] != prior["verification"]["sourceUom"]:
                    conflicts.append("sourceUom")
                if conflicts:
                    counts["conflictingDuplicateRows"] += 1
                    if "duplicate_metadata_conflict" not in prior["verification"]["reviewFlags"]:
                        prior["verification"]["reviewFlags"].append("duplicate_metadata_conflict")
                duplicates.append({"code": code, "retainedSource": prior["source"], "retainedSourceRow": prior["sourceRow"],
                                   "duplicateSource": label, "duplicateSourceRow": source_row, "conflictingFields": conflicts,
                                   "duplicateMetadata": {key: record[key] for key in comparison_fields},
                                   "duplicateSchema": record["verification"]["schema"]})
            else:
                retained[code] = record
        per_source[label] = stats

    records = [retained[code] for code in sorted(retained)]
    counts["uniqueCodes"] = len(records)
    quality = {
        "catalogSchema": "quantity-selection-catalog-v1", "recordsShape": "root array",
        "statusBasis": "historical local export; current ECMS activity is unverified",
        "sourceRowBasis": "one-based physical CSV start line; quoted multiline records counted as one record",
        "duplicatePolicy": "first accepted exact code in supplied source order; master precedes detail supplement",
        "counts": counts, "sources": sources, "perSource": per_source,
        "schemaCounts": dict(sorted(schema_counts.items())),
        "coverage": {"uniquePrefixes": len({r["prefix"] for r in records}),
                     "units": dict(sorted(Counter(r["uom"] for r in records).items())),
                     "disciplines": dict(sorted(Counter(r["discipline"] for r in records).items())),
                     "statuses": dict(sorted(Counter(r["status"] for r in records).items())),
                     "unknownUnitCodes": [r["code"] for r in records if not r["verification"]["unitKnown"]],
                     "missingPrefixDescriptionCodes": [r["code"] for r in records if not r["prefixDescription"]]},
        "rejectionCounts": dict(sorted(Counter(r["reason"] for r in rejected).items())),
        "rejectedRows": rejected, "duplicates": duplicates,
        "prefixMetadata": {"inputRows": prefix_rows, "uniquePrefixes": len(prefix_descriptions),
                           "rejectedRows": prefix_rejections, "duplicateRows": prefix_duplicates},
        "unitNormalization": {"method": "case-sensitive exact dictionary after trimming surrounding whitespace; no dimensional conversion",
                              "unknownOutput": "Unknown; raw value retained in verification.sourceUom",
                              "dictionary": dict(sorted(UOM_MAP.items()))},
        "disciplineClassification": {"method": "explicit prefix dictionary; suggestion only, project choice editable",
                                     "fallback": "Unassigned", "dictionary": dict(sorted(DISCIPLINE_MAP.items()))},
        "limitations": ["Historical Active status is not verified against current ECMS.",
                        "No specification, payment, rounding, price or price-justification conclusion is inferred.",
                        "Discipline is a suggested project routing choice and requires engineering confirmation.",
                        "Only the normal detail, normal master and identified shifted master schemas are recognized."],
    }
    return records, quality


def main():
    default_root = Path(__file__).resolve().parents[3]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=default_root)
    args = parser.parse_args()
    root = args.root.resolve()
    records, quality = build_catalog([root / "Old/ECMS_Complete_Master_Items.csv", root / "Old/ECMS_0201_Items.csv"],
                                     root / "Old/ECMS_Prefix_Knowledge_Base.csv", root=root)
    destination = root / "workbooks/quantity-standard"
    for name, data in [("item-catalog.json", records), ("catalog-quality.json", quality)]:
        (destination / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"catalog": str(destination / "item-catalog.json"), "counts": quality["counts"]}))


if __name__ == "__main__":
    main()

```


## New file: workbooks/quantity-standard/selection-catalog-tests.py

```python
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

```
