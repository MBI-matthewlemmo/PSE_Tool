"""Neutral CSV adapters; native design-system exports require an explicit mapping."""
from __future__ import annotations

import csv
import io
import re
from datetime import date

from .domain import decimal_string, decimal_value, normalize_unit


_HEADER_ALIASES = {
    "item": "item_code", "item_number": "item_code", "item_no": "item_code", "pay_item": "item_code",
    "qty": "quantity", "uom": "unit", "units": "unit", "source": "source_id",
    "price": "unit_price", "bid_price": "unit_price", "date": "letting_date",
    "bid_date": "letting_date", "contract": "contract_id", "bidder": "bidder_id", "line": "line_id",
}
_QUANTITY_FIELDS = ("item_code", "quantity", "unit", "description", "source_id", "location", "phase")
_BID_FIELDS = ("contract_id", "bidder_id", "line_id", "item_code", "unit", "district", "letting_date", "quantity", "unit_price")


def _header(value):
    return _HEADER_ALIASES.get(key := re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_"), key)


def _rows(text, mapping=None):
    if not isinstance(text, str):
        raise ValueError("CSV input must be text")
    if len(text) > 10_000_000:
        raise ValueError("CSV exceeds the supported import size")
    if mapping is not None and (not isinstance(mapping, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in mapping.items())):
        raise ValueError("CSV mapping must map canonical field names to header names")
    reader = csv.reader(io.StringIO(text.lstrip("\ufeff")), strict=True)
    try:
        original = next(reader)
    except StopIteration:
        raise ValueError("CSV header is required") from None
    except csv.Error as exc:
        raise ValueError(f"Invalid CSV header: {exc}") from None
    headers = [_header(name) for name in original]
    if any(not name for name in headers) or len(set(headers)) != len(headers):
        raise ValueError("CSV header names must be nonempty and unique")
    if mapping:
        inverse = {_header(source): target for target, source in mapping.items()}
        if len(inverse) != len(mapping):
            raise ValueError("CSV mapping cannot reuse a source column")
        unknown = set(inverse) - set(headers)
        if unknown:
            raise ValueError(f"Mapped CSV headers are missing: {', '.join(sorted(unknown))}")
        headers = [inverse.get(name, name) for name in headers]
        if len(set(headers)) != len(headers):
            raise ValueError("CSV mapping produces duplicate canonical fields")
    return headers, reader


def _numeric(value, field, *, positive=False):
    token = str(value).strip()
    if "," in token:
        if not re.fullmatch(r"[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?", token):
            raise ValueError(f"{field} has invalid thousands separators")
        token = token.replace(",", "")
    return decimal_string(decimal_value(token, field, nonnegative=True, positive=positive))


def _required(record, field):
    value = record.get(field, "").strip()
    if not value:
        raise ValueError(f"Missing required field: {field}")
    return value


def parse_quantity_csv(text: str, mapping: dict | None = None) -> dict:
    """Return accepted normalized records and separate row-numbered validation errors."""
    records, errors = [], []
    try:
        headers, reader = _rows(text, mapping)
        missing = {"item_code", "quantity", "unit"} - set(headers)
        if missing:
            raise ValueError(f"CSV required headers are missing: {', '.join(sorted(missing))}")
    except ValueError as exc:
        return {"records": [], "errors": [{"row": 1, "message": str(exc)}]}
    row_number = 1
    try:
        for values in reader:
            row_number = reader.line_num
            if not values or all(not cell.strip() for cell in values):
                continue
            try:
                if len(values) != len(headers):
                    raise ValueError("CSV row has a different number of columns than the header")
                raw = dict(zip(headers, values))
                record = {name: raw.get(name, "").strip() for name in _QUANTITY_FIELDS}
                record["item_code"] = _required(raw, "item_code")
                record["quantity"] = _numeric(_required(raw, "quantity"), "quantity")
                record["unit"] = normalize_unit(_required(raw, "unit"))
                record["source_id"] = record["source_id"] or f"row:{row_number}"
                records.append(record)
            except ValueError as exc:
                errors.append({"row": row_number, "message": str(exc)})
    except csv.Error as exc:
        errors.append({"row": reader.line_num, "message": f"Invalid CSV: {exc}"})
    return {"records": records, "errors": errors}


def parse_bid_csv(text: str) -> list[dict]:
    """Read exact comparable identities. Any invalid bid row rejects this import."""
    headers, reader = _rows(text)
    missing = set(_BID_FIELDS) - set(headers)
    if missing:
        raise ValueError(f"Bid CSV required headers are missing: {', '.join(sorted(missing))}")
    records = []
    try:
        for values in reader:
            if not values or all(not cell.strip() for cell in values):
                continue
            try:
                if len(values) != len(headers):
                    raise ValueError("CSV row has a different number of columns than the header")
                raw = dict(zip(headers, values))
                record = {field: _required(raw, field) for field in _BID_FIELDS}
                record["unit"] = normalize_unit(record["unit"])
                record["quantity"] = _numeric(record["quantity"], "quantity", positive=True)
                record["unit_price"] = _numeric(record["unit_price"], "unit_price", positive=True)
                record["letting_date"] = date.fromisoformat(record["letting_date"]).isoformat()
                for field in ("source_id", "description", "location", "phase"):
                    if raw.get(field, "").strip():
                        record[field] = raw[field].strip()
                records.append(record)
            except ValueError as exc:
                raise ValueError(f"Bid CSV row {reader.line_num}: {exc}") from None
    except csv.Error as exc:
        raise ValueError(f"Invalid bid CSV at row {reader.line_num}: {exc}") from None
    return records
