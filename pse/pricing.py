"""Auditable comparable selection and quantity-weighted descriptive pricing."""
from __future__ import annotations

from datetime import date
from decimal import Decimal, localcontext

from .domain import decimal_string, decimal_value, normalize_unit


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} is required")
    return value.strip()


def _date(value, field):
    try:
        return date.fromisoformat(_text(value, field))
    except ValueError:
        raise ValueError(f"{field} must be an ISO date (YYYY-MM-DD)") from None


def _observation(raw):
    if not isinstance(raw, dict):
        raise ValueError("Bid observation must be an object")
    fields = ("contract_id", "bidder_id", "line_id", "item_code", "district")
    record = {field: _text(raw.get(field), field) for field in fields}
    record["unit"] = normalize_unit(raw.get("unit"))
    record["letting_date"] = _date(raw.get("letting_date"), "letting_date").isoformat()
    record["quantity"] = decimal_string(decimal_value(raw.get("quantity"), "quantity", positive=True))
    record["unit_price"] = decimal_string(decimal_value(raw.get("unit_price"), "unit_price", positive=True))
    record["identity"] = [record[field] for field in ("contract_id", "bidder_id", "line_id", "item_code", "unit", "letting_date")]
    for field in ("source_id", "description", "location", "phase"):
        if raw.get(field):
            record[field] = str(raw[field])
    return record


def _quantile(sorted_rows, fraction, *, midpoint=False):
    total_weight = sum((Decimal(row["weight"]) for row in sorted_rows), Decimal(0))
    threshold = total_weight * fraction
    cumulative = Decimal(0)
    for index, row in enumerate(sorted_rows):
        cumulative += Decimal(row["weight"])
        if cumulative >= threshold:
            price = Decimal(row["unit_price"])
            if midpoint and cumulative == threshold and index + 1 < len(sorted_rows):
                return (price + Decimal(sorted_rows[index + 1]["unit_price"])) / 2
            return price
    return Decimal(sorted_rows[-1]["unit_price"])


def suggest_price(observations: list[dict], item_code, unit, district, estimate_date) -> dict:
    """Select exact item/unit/district historical bids; never fill missing prices."""
    if not isinstance(observations, list):
        raise ValueError("observations must be a list")
    requested_code = _text(item_code, "item_code")
    requested_unit = normalize_unit(unit)
    requested_district = _text(district, "district")
    requested_date = _date(estimate_date, "estimate_date")
    unique, conflicted, errors, provenance = {}, set(), [], {}
    duplicates_removed, excluded_count = 0, 0
    for index, raw in enumerate(observations):
        try:
            row = _observation(raw)
        except ValueError as exc:
            errors.append({"row": index + 1, "message": str(exc)})
            continue
        identity = tuple(row["identity"])
        provenance.setdefault(identity, []).append({"row": index + 1, **row})
        if identity in unique:
            duplicates_removed += 1
            previous = unique[identity]
            if any(row[field] != previous[field] for field in ("district", "quantity", "unit_price")):
                conflicted.add(identity)
                errors.append({"row": index + 1, "identity": list(identity), "message": "Conflicting values for the same bid identity; identity excluded"})
            continue
        unique[identity] = row
    comparables = []
    for identity, row in unique.items():
        if identity in conflicted:
            excluded_count += 1
            continue
        if (row["item_code"] != requested_code or row["unit"] != requested_unit or row["district"] != requested_district or date.fromisoformat(row["letting_date"]) > requested_date):
            excluded_count += 1
            continue
        row["weight"] = row["quantity"]
        comparables.append(row)
    comparables.sort(key=lambda row: tuple(row["identity"]))
    result = {"status": "suggested" if comparables else "missing", "item_code": requested_code, "unit": requested_unit,
              "district": requested_district, "estimate_date": requested_date.isoformat(), "suggested_price": None,
              "spread": None, "count": len(comparables), "comparables": comparables, "duplicates_removed": duplicates_removed,
              "excluded_count": excluded_count, "errors": errors,
              "duplicates": [{"identity": list(identity), "conflicted": identity in conflicted, "observations": provenance[identity]}
                             for identity in sorted(provenance) if len(provenance[identity]) > 1],
              "weighting": "bid quantity; exact district and dates on or before estimate date; no implicit escalation",
              "basis": "Historical comparable suggestion requires estimator review" if comparables else "No valid exact item/unit/district historical comparables"}
    if comparables:
        by_price = sorted(comparables, key=lambda row: (Decimal(row["unit_price"]), tuple(row["identity"])))
        with localcontext() as context:
            context.prec = 50
            median = _quantile(by_price, Decimal("0.5"), midpoint=True)
            result["suggested_price"] = decimal_string(median)
            result["spread"] = {"min": by_price[0]["unit_price"], "q1": decimal_string(_quantile(by_price, Decimal("0.25"))),
                                "median": decimal_string(median), "q3": decimal_string(_quantile(by_price, Decimal("0.75"))), "max": by_price[-1]["unit_price"]}
    return result
