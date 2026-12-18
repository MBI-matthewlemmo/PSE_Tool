"""Decimal calculation contracts. These formulas are engineering tools, not policy."""
from __future__ import annotations

import ast
import re
from decimal import Decimal, DecimalException, localcontext


_UNIT_ALIASES = {
    "EACH": "EA", "COUNT": "EA", "UNIT": "EA", "UNITS": "EA",
    "LF": "FT", "LIN FT": "FT", "LINEAR FEET": "FT", "FEET": "FT", "FOOT": "FT",
    "YARD": "YD", "YARDS": "YD", "INCH": "IN", "INCHES": "IN",
    "METER": "M", "METERS": "M", "METRE": "M", "METRES": "M",
    "SF": "SF", "SQ FT": "SF", "FT2": "SF", "SQUARE FEET": "SF",
    "SQ YD": "SY", "YD2": "SY", "SQUARE YARDS": "SY",
    "SQ M": "M2", "SQUARE METERS": "M2",
    "CU FT": "CF", "FT3": "CF", "CUBIC FEET": "CF",
    "CU YD": "CY", "YD3": "CY", "CUBIC YARDS": "CY",
    "CU M": "M3", "CUBIC METERS": "M3",
    "TONS": "TON", "SHORT TON": "TON", "SHORT TONS": "TON",
    "LUMP SUM": "LS", "LUMP-SUM": "LS", "HOURS": "HOUR", "HR": "HOUR",
    "POUNDS": "LB", "LBS": "LB", "KILOGRAMS": "KG",
}
_LENGTH_METERS = {"FT": Decimal("0.3048"), "YD": Decimal("0.9144"), "IN": Decimal("0.0254"), "M": Decimal("1")}
_AREA_UNITS = {"SF": "FT", "SY": "YD", "M2": "M"}
_VOLUME_UNITS = {"CF": "FT", "CY": "YD", "M3": "M"}
_ALL_UNITS = set(_LENGTH_METERS) | set(_AREA_UNITS) | set(_VOLUME_UNITS) | {"EA", "TON", "LS", "HOUR", "LB", "KG"}


def decimal_value(value, field="value", *, nonnegative=False, positive=False) -> Decimal:
    """Parse a finite bounded decimal without converting through binary floats."""
    if isinstance(value, bool) or value is None or isinstance(value, (dict, list, tuple)):
        raise ValueError(f"{field} must be a finite decimal")
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value).strip())
    except (ValueError, DecimalException):
        raise ValueError(f"{field} must be a finite decimal") from None
    if not result.is_finite() or len(result.as_tuple().digits) > 200 or abs(result.adjusted()) > 100:
        raise ValueError(f"{field} must be a finite decimal within supported bounds")
    if nonnegative and result < 0:
        raise ValueError(f"{field} must be nonnegative")
    if positive and result <= 0:
        raise ValueError(f"{field} must be greater than zero")
    return result


def decimal_string(value: Decimal) -> str:
    """JSON-safe fixed notation; retain precision and omit meaningless trailing zeros."""
    value = decimal_value(value)
    if not value:
        return "0"
    result = format(value, "f")
    return result.rstrip("0").rstrip(".") if "." in result else result


def normalize_unit(unit: str) -> str:
    if not isinstance(unit, str) or not unit.strip():
        raise ValueError("unit is required")
    key = re.sub(r"\s+", " ", unit.strip().upper().replace("²", "2").replace("³", "3").replace(".", ""))
    key = _UNIT_ALIASES.get(key, key)
    if key not in _ALL_UNITS:
        raise ValueError(f"Unsupported unit: {unit}")
    return key


def evaluate_formula(expression: str, inputs: dict) -> Decimal:
    """Evaluate only decimal literals, explicit input names and arithmetic AST nodes."""
    if not isinstance(expression, str) or not expression.strip() or len(expression) > 2048:
        raise ValueError("A formula of at most 2048 characters is required")
    if not isinstance(inputs, dict):
        raise ValueError("Formula inputs must be an object")
    values = {}
    for name, value in inputs.items():
        if not isinstance(name, str) or not name.isidentifier() or name.startswith("_"):
            raise ValueError("Formula input names must be public identifiers")
        values[name] = decimal_value(value, name)
    try:
        tree = ast.parse(expression.strip(), mode="eval")
    except (SyntaxError, ValueError, RecursionError):
        raise ValueError("Invalid formula syntax") from None
    if sum(1 for _ in ast.walk(tree)) > 256:
        raise ValueError("Formula exceeds the operation limit")

    def visit(node, depth=0):
        if depth > 40:
            raise ValueError("Formula exceeds the nesting limit")
        if isinstance(node, ast.Expression):
            return visit(node.body, depth + 1)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
                raise ValueError("Only numeric constants are allowed")
            # Recover the token itself: AST floats have already lost decimal precision.
            literal = ast.get_source_segment(expression.strip(), node)
            if not literal or not re.fullmatch(r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", literal):
                raise ValueError("Use decimal numeric literals")
            return decimal_value(literal, "formula literal")
        if isinstance(node, ast.Name):
            if node.id not in values:
                raise ValueError(f"Missing formula input: {node.id}")
            return values[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = visit(node.operand, depth + 1)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)):
            left, right = visit(node.left, depth + 1), visit(node.right, depth + 1)
            if isinstance(node.op, ast.Add):
                result = left + right
            elif isinstance(node.op, ast.Sub):
                result = left - right
            elif isinstance(node.op, ast.Mult):
                result = left * right
            elif isinstance(node.op, ast.Div):
                if right == 0:
                    raise ValueError("Formula division by zero")
                result = left / right
            else:
                if right != right.to_integral_value() or abs(right) > 100:
                    raise ValueError("Formula powers require integer exponents between -100 and 100")
                if left == 0 and right <= 0:
                    raise ValueError("Zero cannot have a nonpositive exponent")
                result = left ** int(right)
            return decimal_value(result, "formula result")
        raise ValueError("Formula permits only numeric inputs and +, -, *, /, **")

    try:
        with localcontext() as context:
            context.prec = 50
            return decimal_value(visit(tree), "formula result")
    except (DecimalException, OverflowError, RecursionError):
        raise ValueError("Invalid or unsupported formula arithmetic") from None


def calculate_quantity(method: str, inputs: dict, unit: str) -> dict:
    """Calculate a quantity with explicit dimension conversions and input evidence."""
    if not isinstance(inputs, dict):
        raise ValueError("Quantity inputs must be an object")
    if not isinstance(method, str):
        raise ValueError("Quantity method is required")
    method = method.strip().lower()
    output_unit = normalize_unit(unit)

    def required(name, alias=None):
        value = inputs.get(name, inputs.get(alias) if alias else None)
        if value is None or value == "":
            raise ValueError(f"Missing quantity input: {name}")
        return decimal_value(value, name, nonnegative=True)

    def length_unit(name, default):
        value = normalize_unit(inputs.get(name, default))
        if value not in _LENGTH_METERS:
            raise ValueError(f"{name} must be a length unit")
        return value

    evidence = {}
    try:
        with localcontext() as context:
            context.prec = 50
            if method == "manual":
                result = required("quantity", "value")
                formula = "quantity"
                evidence["quantity"] = decimal_string(result)
            elif method == "count":
                if output_unit != "EA":
                    raise ValueError("count requires EA output")
                result = required("count", "quantity")
                if result != result.to_integral_value():
                    raise ValueError("count must be a whole number")
                formula = "count"
                evidence["count"] = decimal_string(result)
            elif method in {"length", "area", "volume", "asphalt_tonnage"}:
                input_unit = length_unit("input_unit", "FT")
                length = required("length")
                evidence.update(length=decimal_string(length), input_unit=input_unit)
                numerator = length * _LENGTH_METERS[input_unit]
                if method == "length":
                    if output_unit not in _LENGTH_METERS:
                        raise ValueError("length requires a length output unit")
                    result = numerator / _LENGTH_METERS[output_unit]
                    formula = "length converted from input_unit to output unit"
                else:
                    width = required("width")
                    width_unit = length_unit("width_unit", input_unit)
                    numerator *= width * _LENGTH_METERS[width_unit]
                    evidence.update(width=decimal_string(width), width_unit=width_unit)
                    if method == "area":
                        if output_unit not in _AREA_UNITS:
                            raise ValueError("area requires an area output unit")
                        result = numerator / (_LENGTH_METERS[_AREA_UNITS[output_unit]] ** 2)
                        formula = "length * width converted to output area unit"
                    else:
                        is_asphalt = method == "asphalt_tonnage"
                        depth_name = "thickness" if is_asphalt else "depth"
                        depth = required(depth_name, "depth" if is_asphalt else "thickness")
                        depth_unit = length_unit("thickness_unit" if is_asphalt else "depth_unit", inputs.get("depth_unit", "IN") if is_asphalt else input_unit)
                        numerator *= depth * _LENGTH_METERS[depth_unit]
                        evidence[depth_name] = decimal_string(depth)
                        evidence[f"{depth_name}_unit"] = depth_unit
                        if is_asphalt:
                            if output_unit != "TON":
                                raise ValueError("asphalt_tonnage requires TON (short tons) output")
                            density = decimal_value(required("density_lb_ft3"), "density_lb_ft3", positive=True)
                            result = numerator * density / ((_LENGTH_METERS["FT"] ** 3) * Decimal("2000"))
                            evidence["density_lb_ft3"] = decimal_string(density)
                            formula = "volume in cubic feet * supplied density_lb_ft3 / 2000"
                        else:
                            if output_unit not in _VOLUME_UNITS:
                                raise ValueError("volume requires a volume output unit")
                            result = numerator / (_LENGTH_METERS[_VOLUME_UNITS[output_unit]] ** 3)
                            formula = "length * width * depth converted to output volume unit"
            else:
                raise ValueError(f"Unsupported quantity method: {method}")
            result_text = decimal_string(decimal_value(result, "quantity", nonnegative=True))
    except DecimalException:
        raise ValueError("Quantity exceeds supported arithmetic bounds") from None
    return {"method": method, "quantity": result_text, "result": result_text, "unit": output_unit, "formula": formula, "inputs": evidence}


def calculate_allowance(base, rate, inclusive=False) -> str:
    """Rate is a fraction; inclusive rates are fractions of the final total."""
    base_value = decimal_value(base, "base", nonnegative=True)
    rate_value = decimal_value(rate, "rate", nonnegative=True)
    if not isinstance(inclusive, bool):
        raise ValueError("inclusive must be true or false")
    if inclusive and rate_value >= 1:
        raise ValueError("Inclusive allowance rate must be less than one")
    with localcontext() as context:
        context.prec = 50
        amount = base_value * rate_value
        if inclusive:
            amount /= 1 - rate_value
        return decimal_string(amount)


def calculate_fixed_allowance(amount) -> str:
    """A fixed allowance is a supplied amount, retained without a percentage."""
    return decimal_string(decimal_value(amount, "fixed allowance", nonnegative=True))


def calculate_scenario(base, eligible, base_index, scenario_index) -> dict:
    """Apply a supplied index ratio solely to the supplied eligible cost subset."""
    base_value = decimal_value(base, "base", nonnegative=True)
    eligible_value = decimal_value(eligible, "eligible", nonnegative=True)
    base_index_value = decimal_value(base_index, "base_index", positive=True)
    scenario_index_value = decimal_value(scenario_index, "scenario_index", positive=True)
    if eligible_value > base_value:
        raise ValueError("eligible cost cannot exceed base total")
    with localcontext() as context:
        context.prec = 50
        ratio = scenario_index_value / base_index_value
        adjustment = eligible_value * (ratio - 1)
        return {"base": decimal_string(base_value), "eligible": decimal_string(eligible_value), "base_index": decimal_string(base_index_value), "scenario_index": decimal_string(scenario_index_value), "ratio": decimal_string(ratio), "adjustment": decimal_string(adjustment), "total": decimal_string(base_value + adjustment)}
