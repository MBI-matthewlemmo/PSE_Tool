"""Transactional project workflow and independent, revision-specific reviews."""
from __future__ import annotations

import base64
import binascii
import csv
import hashlib
import hmac
import json
import secrets
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP, localcontext
from pathlib import Path

from .db import Database
from .domain import calculate_allowance, calculate_quantity, decimal_string, decimal_value, normalize_unit
from .imports import parse_bid_csv, parse_quantity_csv
from .pricing import suggest_price
from .rules import evaluate_item


class Conflict(ValueError):
    pass


class Forbidden(ValueError):
    pass


class Validation(ValueError):
    pass


class NotFound(ValueError):
    pass


def _now():
    return datetime.now(timezone.utc).isoformat()


def _id():
    return uuid.uuid4().hex


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _hash(value):
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def _money(value):
    return format(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), ".2f")


def _required(values, key):
    value = values.get(key)
    if not isinstance(value, str) or not value.strip():
        raise Validation(f"{key} is required")
    return value.strip()


def _clean(values):
    # Aggregate item quantity is metadata; calculated_quantity is durable
    # evidence in quantity revisions and must survive every subsequent edit.
    metadata = {"id", "revision", "fingerprint", "review_status", "review_id", "quantity",
                "extended_cost", "created_by", "updated_by", "created_at", "updated_at", "expected_revision"}
    return {key: value for key, value in values.items() if key not in metadata}


_IMPORT_PROVENANCE = {"source_import_id", "import_id", "source_hash", "synthetic_source_id", "source_design_revision"}


class PSEService:
    def __init__(self, root: Path, seed=False):
        self.root = Path(root).resolve()
        self.repository = Path(__file__).resolve().parents[1]
        self.db = Database(self.root)
        # Seed creation is explicit in the server, never an implicit reopen edit.

    def _one(self, connection, sql, params=(), message="Record not found"):
        row = connection.execute(sql, params).fetchone()
        if row is None:
            raise NotFound(message)
        return dict(row)

    def _actor(self, connection, actor, roles=None):
        identifier = actor.get("id") if isinstance(actor, dict) else actor
        row = connection.execute("SELECT id,username,role,active FROM users WHERE id=?", (identifier,)).fetchone()
        if row is None or not row["active"]:
            raise Forbidden("Authenticated active user is required")
        user = {key: row[key] for key in ("id", "username", "role")}
        if roles and user["role"] not in roles:
            raise Forbidden("This action is not permitted for your stored role")
        return user

    def _project(self, connection, pid, lock=False):
        suffix = " FOR UPDATE" if lock and connection.postgres else ""
        row = self._one(connection, "SELECT * FROM projects WHERE id=?" + suffix, (pid,), "Project not found")
        return {**json.loads(row["data"]), "id": row["id"], "name": row["name"], "version": row["version"],
                "created_by": row["created_by"], "created_at": row["created_at"]}

    def _audit(self, connection, pid, actor, event, subject_id=None, data=None):
        connection.execute("INSERT INTO audit VALUES (?,?,?,?,?,?,?)",
                           (_id(), pid, actor["id"] if actor else None, event, subject_id, _json(data or {}), _now()))

    def _touch(self, connection, pid, actor, event, subject_id=None, data=None):
        connection.execute("UPDATE projects SET version=version+1 WHERE id=?", (pid,))
        self._audit(connection, pid, actor, event, subject_id, data)

    @contextmanager
    def _mutation(self, pid, actor, roles=("Engineer", "Administrator")):
        with self.db.transaction() as connection:
            user = self._actor(connection, actor, roles)
            project = self._project(connection, pid, lock=True)
            yield connection, user, project

    def create_user(self, username, password, role):
        username = _required({"username": username}, "username")
        if not isinstance(password, str) or len(password) < 12:
            raise Validation("Password must contain at least 12 characters")
        if role not in {"Engineer", "Reviewer", "Administrator"}:
            raise Validation("Unknown user role")
        salt = secrets.token_hex(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 310000).hex()
        user = {"id": _id(), "username": username, "role": role}
        with self.db.transaction() as connection:
            if connection.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone():
                raise Conflict("Username already exists")
            connection.execute("INSERT INTO users VALUES (?,?,?,?,?,?)",
                               (user["id"], username, f"pbkdf2_sha256$310000${salt}${digest}", role, 1, _now()))
            self._audit(connection, None, user, "user_created", user["id"], {"username": username, "role": role})
        return user

    def login(self, username, password):
        with self.db.transaction() as connection:
            row = connection.execute("SELECT * FROM users WHERE username=? AND active=1", (username,)).fetchone()
            if row:
                _, rounds, salt, stored = row["password_hash"].split("$")
            else:
                rounds, salt, stored = "310000", "00" * 16, "00" * 32
            supplied = password if isinstance(password, str) else ""
            digest = hashlib.pbkdf2_hmac("sha256", supplied.encode(), bytes.fromhex(salt), int(rounds)).hex()
            if row is None or not hmac.compare_digest(stored, digest):
                raise Forbidden("Invalid username or password")
            user = self._actor(connection, row["id"])
            token = secrets.token_urlsafe(32)
            expiry = (datetime.now(timezone.utc) + timedelta(hours=12)).isoformat()
            connection.execute("INSERT INTO sessions VALUES (?,?,?,?)",
                               (hashlib.sha256(token.encode()).hexdigest(), user["id"], expiry, _now()))
            self._audit(connection, None, user, "login")
            return {"token": token, "user": user, "expires_at": expiry}

    def authenticate(self, token):
        if not isinstance(token, str) or not token:
            raise Forbidden("Session is required")
        with self.db.read() as connection:
            row = connection.execute("SELECT user_id,expires_at FROM sessions WHERE token_hash=?",
                                     (hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
            if row is None or row["expires_at"] <= _now():
                raise Forbidden("Session has expired or was signed out")
            return self._actor(connection, row["user_id"])

    def logout(self, token):
        token_hash = hashlib.sha256(str(token).encode()).hexdigest()
        with self.db.transaction() as connection:
            row = connection.execute("SELECT user_id FROM sessions WHERE token_hash=?", (token_hash,)).fetchone()
            connection.execute("DELETE FROM sessions WHERE token_hash=?", (token_hash,))
            if row:
                self._audit(connection, None, self._actor(connection, row["user_id"]), "logout")
        return {"signed_out": True}

    def create_project(self, actor, values):
        data = _clean(values)
        name = _required(data, "name")
        with self.db.transaction() as connection:
            user = self._actor(connection, actor, ("Engineer", "Administrator"))
            pid = _id()
            connection.execute("INSERT INTO projects VALUES (?,?,?,?,?,?)", (pid, name, 1, _json(data), user["id"], _now()))
            self._audit(connection, pid, user, "project_created", pid, data)
            return self._project(connection, pid)

    def project(self, pid):
        with self.db.read() as connection:
            return self._project(connection, pid)

    def projects(self):
        with self.db.read() as connection:
            return [self._project(connection, row["id"]) for row in connection.execute("SELECT id FROM projects ORDER BY created_at DESC")]

    def _subjects(self, connection, pid, kind=None):
        sql = "SELECT s.*,r.data FROM subjects s JOIN revisions r ON r.subject_id=s.id AND r.revision=s.revision WHERE s.project_id=? AND s.active=1"
        params = [pid]
        if kind:
            sql += " AND s.kind=?"
            params.append(kind)
        sql += " ORDER BY s.created_at,s.id"
        return [{**json.loads(row["data"]), "id": row["id"], "revision": row["revision"],
                 "created_by": row["created_by"], "updated_by": row["updated_by"],
                 "created_at": row["created_at"], "updated_at": row["updated_at"]}
                for row in connection.execute(sql, params)]

    def _subject(self, connection, pid, sid, kind):
        subject = next((value for value in self._subjects(connection, pid, kind) if value["id"] == sid), None)
        if subject is None:
            raise NotFound(f"{kind} not found in this project")
        return subject

    def _write_subject(self, connection, pid, kind, actor, data, current=None):
        now = _now()
        sid, revision = (current["id"], current["revision"] + 1) if current else (_id(), 1)
        parent = data.get("item_id") if kind == "quantity" else None
        if current:
            connection.execute("UPDATE subjects SET revision=?,parent_id=?,updated_by=?,updated_at=? WHERE id=?",
                               (revision, parent, actor["id"], now, sid))
        else:
            connection.execute("INSERT INTO subjects VALUES (?,?,?,?,?,?,?,?,?,?)",
                               (sid, pid, kind, parent, revision, 1, actor["id"], actor["id"], now, now))
        connection.execute("INSERT INTO revisions VALUES (?,?,?,?,?)", (sid, revision, _json(data), actor["id"], now))
        return self._subject(connection, pid, sid, kind)

    @staticmethod
    def _expected(current, values):
        if values.get("expected_revision") != current["revision"]:
            raise Conflict("The subject changed; reload and review the current revision")

    def _item_data(self, values, current=None):
        data = {"classification": "Standard", "discipline": "Roadway", "unit_price": "0", "tags": [],
                "relationships": [], "specification": "", "price_basis": "", **_clean(current or {}), **_clean(values)}
        for field in ("item_code", "description", "unit", "discipline"):
            _required(data, field)
        try:
            data["unit"] = normalize_unit(data["unit"])
            data["unit_price"] = decimal_string(decimal_value(data["unit_price"], "unit_price", nonnegative=True))
            if str(data["classification"]).lower() not in {"standard", "custom", "modified", "proprietary"}:
                raise ValueError("classification must be Standard, Custom, Modified or Proprietary")
            evaluate_item({**data, "proprietary_decision": {}}, {}, [])
        except ValueError as exc:
            raise Validation(str(exc)) from None
        data.pop("proprietary_decision", None)
        return data

    def create_item(self, pid, actor, values):
        with self._mutation(pid, actor) as (connection, user, _):
            item = self._write_subject(connection, pid, "item", user, self._item_data(values))
            self._touch(connection, pid, user, "item_created", item["id"], {"revision": item["revision"]})
            return item

    def update_item(self, pid, sid, actor, values):
        with self._mutation(pid, actor) as (connection, user, _):
            current = self._subject(connection, pid, sid, "item")
            self._expected(current, values)
            data = self._item_data(values, current)
            children = [q for q in self._subjects(connection, pid, "quantity") if q["item_id"] == sid]
            if any(q["unit"] != data["unit"] for q in children):
                raise Validation("Item unit must match all active quantity units")
            item = self._write_subject(connection, pid, "item", user, data, current)
            self._touch(connection, pid, user, "item_revised", sid, {"revision": item["revision"], "reason": values.get("change_reason", "")})
            return item

    def _quantity_data(self, connection, pid, values, current=None):
        data = {"method": "manual", "inputs": {}, "evidence_note": "", "design_revision": "",
                **_clean(current or {}), **_clean(values)}
        item = self._subject(connection, pid, _required(data, "item_id"), "item")
        _required(data, "label")
        try:
            data["unit"] = normalize_unit(data.get("unit", item["unit"]))
            if data["unit"] != item["unit"]:
                raise ValueError("Quantity unit must match its item unit")
            result = calculate_quantity(data["method"], data["inputs"], data["unit"])
        except (ValueError, TypeError) as exc:
            raise Validation(str(exc)) from None
        data["calculated_quantity"] = result["quantity"]
        data["calculation"] = result
        return data

    def create_quantity(self, pid, actor, values):
        with self._mutation(pid, actor) as (connection, user, _):
            if _IMPORT_PROVENANCE & set(values):
                raise Validation("Import provenance can only be attached by the staged import workflow")
            quantity = self._write_subject(connection, pid, "quantity", user, self._quantity_data(connection, pid, values))
            self._touch(connection, pid, user, "quantity_created", quantity["id"], {"revision": 1})
            return quantity

    def update_quantity(self, pid, sid, actor, values):
        with self._mutation(pid, actor) as (connection, user, _):
            current = self._subject(connection, pid, sid, "quantity")
            self._expected(current, values)
            _required(values, "change_reason")
            frozen = _IMPORT_PROVENANCE | {"source_id"}
            if any(key in values and values[key] != current.get(key) for key in frozen):
                raise Validation("Original quantity source provenance is immutable")
            if current.get("source_import_id"):
                measurement_fields = {"inputs", "method", "unit", "item_id", "location", "design_revision", "phase"}
                if any(key in values and values[key] != current.get(key) for key in measurement_fields):
                    category = _required(values, "override_category")
                    if category not in {"design_change", "measurement_correction", "unit_correction", "other"}:
                        raise Validation("Unknown imported quantity override category")
            quantity = self._write_subject(connection, pid, "quantity", user,
                                           self._quantity_data(connection, pid, values, current), current)
            self._touch(connection, pid, user, "quantity_revised", sid, {"revision": quantity["revision"], "reason": values["change_reason"]})
            return quantity

    def _cost_data(self, values, current=None):
        data = {"discipline": "Estimate", "method": "fixed", **_clean(current or {}), **_clean(values)}
        if "method" not in values and "rate" in values:
            data["method"] = "percentage"
        if data["method"] == "fixed":
            for field in ("rate", "base", "inclusive"):
                data.pop(field, None)
            if data.get("basis") in {"subtotal", "inclusive"}:
                data.pop("basis")
        elif data["method"] == "percentage":
            data.pop("amount", None)
            # Basis is a current calculation choice. An explicit subtotal
            # selection clears the old inclusive flag from a prior revision.
            if "basis" in values:
                data["inclusive"] = values["basis"] == "inclusive"
        data["name"] = data.get("name") or data.get("label")
        data["label"] = data.get("label") or data.get("name")
        data["kind"] = data.get("category", data.get("kind", "allowance"))
        if data["kind"] == "allowances":
            data["kind"] = "allowance"
        if data["kind"] not in {"allowance", "non_bid", "contingency"}:
            raise Validation("Cost kind must be allowance, non_bid or contingency")
        data["category"] = "allowances" if data["kind"] == "allowance" else data["kind"]
        _required(data, "name")
        _required(data, "discipline")
        try:
            if data["method"] == "percentage":
                data["method"] = "percentage"
                data["rate"] = decimal_string(decimal_value(data.get("rate"), "rate", nonnegative=True))
                data["inclusive"] = data.get("inclusive") is True or data.get("basis") == "inclusive"
                calculate_allowance("1", data["rate"], data["inclusive"])
                data["base"] = data.get("base", "bid_total")
                if data["base"] not in {"bid_total", "contract_subtotal"}:
                    raise ValueError("Percentage base must be bid_total or contract_subtotal")
            elif data["method"] == "fixed":
                data["amount"] = decimal_string(decimal_value(data.get("amount"), "amount", nonnegative=True))
            else:
                raise ValueError("Cost method must be fixed or percentage")
        except ValueError as exc:
            raise Validation(str(exc)) from None
        return data

    def create_cost(self, pid, actor, values):
        with self._mutation(pid, actor) as (connection, user, _):
            cost = self._write_subject(connection, pid, "cost", user, self._cost_data(values))
            self._touch(connection, pid, user, "cost_created", cost["id"], {"revision": 1})
            return cost

    def update_cost(self, pid, sid, actor, values):
        with self._mutation(pid, actor) as (connection, user, _):
            current = self._subject(connection, pid, sid, "cost")
            self._expected(current, values)
            cost = self._write_subject(connection, pid, "cost", user, self._cost_data(values, current), current)
            self._touch(connection, pid, user, "cost_revised", sid, {"revision": cost["revision"]})
            return cost

    def _review_state(self, connection, pid, kind, sid, fingerprint):
        row = connection.execute("SELECT id,decision FROM reviews WHERE project_id=? AND kind=? AND subject_id=? AND fingerprint=? ORDER BY created_at DESC,id DESC LIMIT 1",
                                 (pid, kind, sid, fingerprint)).fetchone()
        return {"review_status": row["decision"] if row else "pending", "review_id": row["id"] if row else None}

    def _rules(self, connection):
        return [{**json.loads(row["data"]), "id": row["id"], "source_id": row["source_id"], "version": row["version"]}
                for row in connection.execute("SELECT * FROM rule_versions WHERE active=1 ORDER BY rule_key")]

    def _detail(self, connection, pid):
        with localcontext() as context:
            # Input decimals are bounded to 200 digits and exponent +/-100.
            # Keep sums and products exact before explicit cent rounding.
            context.prec = 500
            return self._detail_values(connection, pid)

    def _detail_values(self, connection, pid):
        project = self._project(connection, pid)
        items = self._subjects(connection, pid, "item")
        quantities = self._subjects(connection, pid, "quantity")
        costs = self._subjects(connection, pid, "cost")
        rules = self._rules(connection)
        rule_signature = _hash(rules)
        for quantity in quantities:
            quantity["fingerprint"] = _hash({"id": quantity["id"], "revision": quantity["revision"], "data": _clean(quantity)})
            quantity.update(self._review_state(connection, pid, "quantity", quantity["id"], quantity["fingerprint"]))
        bid = Decimal("0")
        for item in items:
            children = [q for q in quantities if q["item_id"] == item["id"]]
            quantity = sum((Decimal(q["calculated_quantity"]) for q in children), Decimal("0"))
            item["quantity"] = decimal_string(quantity)
            item["extended_cost"] = _money(quantity * Decimal(item["unit_price"]))
            bid += Decimal(item["extended_cost"])
            item["fingerprint"] = _hash({"id": item["id"], "revision": item["revision"], "data": _clean(item),
                                          "quantities": sorted((q["id"], q["fingerprint"], q["review_status"], q["review_id"]) for q in children), "rules": rule_signature})
            item.update(self._review_state(connection, pid, "item", item["id"], item["fingerprint"]))
        fixed_contract = sum((Decimal(c["amount"]) for c in costs if c["method"] == "fixed" and c["kind"] != "non_bid"), Decimal("0"))
        cost_totals = {"allowance": Decimal("0"), "non_bid": Decimal("0"), "contingency": Decimal("0")}
        for cost in costs:
            base = bid + fixed_contract if cost.get("base") == "contract_subtotal" else bid
            amount = Decimal(calculate_allowance(decimal_string(base), cost["rate"], cost.get("inclusive", False))) if cost["method"] == "percentage" else Decimal(cost["amount"])
            cost["calculated_amount"] = _money(amount)
            cost["fingerprint"] = _hash({"id": cost["id"], "revision": cost["revision"], "data": _clean(cost),
                                          "base_amount": decimal_string(base) if cost["method"] == "percentage" else None})
            cost.update(self._review_state(connection, pid, "cost", cost["id"], cost["fingerprint"]))
            cost_totals[cost["kind"]] += Decimal(cost["calculated_amount"])
        findings = []
        for item in items:
            try:
                candidate = {**item, "proprietary_decision": {}}
                if str(item.get("classification", "")).lower() == "proprietary":
                    candidate["description"] = "Proprietary classification. " + item["description"]
                evaluated = evaluate_item(candidate, project, items, rules)
            except ValueError as exc:
                raise Validation(str(exc)) from None
            missing = [field for field in ("specification", "price_basis") if not item.get(field)]
            if not any(q["item_id"] == item["id"] for q in quantities):
                missing.append("quantity")
            if missing:
                evaluated.append({"key": "estimate-evidence", "title": "Complete item estimate evidence", "severity": "blocking",
                                  "basis": "Companion workflow validation", "source": {"type": "workflow", "verified": False},
                                  "required_action": "Provide quantity, specification and price basis", "details": {"missing_fields": missing}})
            for finding in evaluated:
                finding_id = _hash([pid, item["id"], finding["key"]])[:32]
                matching_ids = finding["details"].get("matching_item_ids", [])
                fingerprint = _hash({"item_id": item["id"], "item_revision": item["revision"], "data": _clean(item), "finding": finding,
                                     "quantities": [(q["id"], q["fingerprint"]) for q in quantities if q["item_id"] == item["id"]],
                                     "related": [(v["id"], v["revision"]) for v in items if v["id"] in matching_ids]})
                row = connection.execute("SELECT * FROM dispositions WHERE project_id=? AND finding_id=? AND fingerprint=? ORDER BY created_at DESC,id DESC LIMIT 1",
                                         (pid, finding_id, fingerprint)).fetchone()
                findings.append({**finding, "id": finding_id, "item_id": item["id"], "fingerprint": fingerprint,
                                 "status": row["resolution"] if row else "pending",
                                 "disposition": {**json.loads(row["data"]), "id": row["id"], "actor_id": row["actor_id"]} if row else None})
        # An item reviewer accepts the current independent dispositions along
        # with calculation reviews. A changed scope decision reopens that item.
        # Findings depend on item data, not this approval fingerprint, avoiding
        # a cycle between finding resolutions and item review state.
        for item in items:
            item["fingerprint"] = _hash({"evidence": item["fingerprint"], "findings": [
                (f["id"], f["fingerprint"], f["status"], f["disposition"]["id"] if f["disposition"] else None)
                for f in findings if f["item_id"] == item["id"]]})
            item.update(self._review_state(connection, pid, "item", item["id"], item["fingerprint"]))
        disciplines = []
        for name in sorted({i["discipline"] for i in items} | {c["discipline"] for c in costs}):
            group_items = [i for i in items if i["discipline"] == name]
            group_costs = [c for c in costs if c["discipline"] == name]
            fingerprint = _hash({"name": name, "items": [(i["id"], i["fingerprint"], i["review_status"], i["review_id"]) for i in group_items],
                                 "costs": [(c["id"], c["fingerprint"], c["review_status"], c["review_id"]) for c in group_costs]})
            disciplines.append({"name": name, "id": name, "fingerprint": fingerprint,
                                **self._review_state(connection, pid, "discipline", name, fingerprint)})
        blocking = sum(f["severity"] == "blocking" and f["status"] != "resolved" for f in findings) + (not items)
        recommendations = sum(f["severity"] == "recommendation" and f["status"] != "resolved" for f in findings)
        pending = sum(v["review_status"] != "accepted" for v in quantities + items + costs + disciplines)
        base_estimate = bid + cost_totals["allowance"]
        contract = base_estimate + cost_totals["contingency"]
        totals = {"bid_total": _money(bid), "allowances": _money(cost_totals["allowance"]), "non_bid": _money(cost_totals["non_bid"]),
                  "base_estimate": _money(base_estimate), "contingency": _money(cost_totals["contingency"]),
                  "contract_total": _money(contract), "project_total": _money(contract + cost_totals["non_bid"])}
        imports = [self._import_row(row) for row in connection.execute("SELECT * FROM imports WHERE project_id=? ORDER BY created_at DESC", (pid,))]
        releases = [self._release_row(row) for row in connection.execute("SELECT * FROM releases WHERE project_id=? ORDER BY created_at DESC", (pid,))]
        audit = [{"id": row["id"], "event": row["event"], "actor_id": row["actor_id"], "subject_id": row["subject_id"],
                  "data": json.loads(row["data"]), "created_at": row["created_at"]}
                 for row in connection.execute("SELECT * FROM audit WHERE project_id=? ORDER BY created_at,id", (pid,))]
        return {"project": project, "items": items, "quantities": quantities, "disciplines": disciplines, "findings": findings,
                "cost_components": costs, "totals": totals, "readiness": {"ready": not (blocking or pending or recommendations),
                "blocking_count": int(blocking), "pending_reviews": pending, "pending_recommendations": recommendations},
                "imports": imports, "releases": releases, "audit": audit,
                "sources": [{**json.loads(row["data"]), "id": row["id"], "project_id": row["project_id"]}
                            for row in connection.execute("SELECT * FROM sources WHERE project_id=? OR project_id IS NULL ORDER BY created_at,id", (pid,))]}

    def detail(self, pid):
        with self.db.read() as connection:
            return self._detail(connection, pid)

    def _authors(self, connection, pid, subject_ids):
        if not subject_ids:
            return set()
        placeholders = ",".join("?" for _ in subject_ids)
        return {row["author_id"] for row in connection.execute(
            "SELECT DISTINCT r.author_id FROM revisions r JOIN subjects s ON s.id=r.subject_id WHERE s.project_id=? AND s.id IN (" + placeholders + ")",
            [pid, *subject_ids])}

    def review(self, pid, actor, values):
        with self._mutation(pid, actor, ("Reviewer", "Administrator")) as (connection, user, _):
            kind = values.get("kind")
            kind = "cost" if kind == "cost_component" else kind
            if kind not in {"quantity", "item", "discipline", "cost"}:
                raise Validation("Unknown review kind")
            sid = _required(values, "subject_id")
            detail = self._detail(connection, pid)
            collection = {"quantity": "quantities", "item": "items", "discipline": "disciplines", "cost": "cost_components"}[kind]
            subject = next((v for v in detail[collection] if v["id"] == sid), None)
            if subject is None:
                raise NotFound("Review subject not found")
            if kind != "discipline" and values.get("revision") != subject["revision"]:
                raise Conflict("Review revision is stale or missing")
            if values.get("fingerprint") != subject["fingerprint"]:
                raise Conflict("Review dependencies changed; reload current evidence")
            author_subjects = [sid]
            if kind == "item":
                author_subjects += [q["id"] for q in detail["quantities"] if q["item_id"] == sid]
            if kind == "discipline":
                author_subjects = [v["id"] for v in detail["items"] + detail["cost_components"] if v["discipline"] == sid]
                author_subjects += [q["id"] for q in detail["quantities"] if q["item_id"] in author_subjects]
            authors = self._authors(connection, pid, author_subjects)
            if user["id"] in authors:
                raise Forbidden("Authors cannot independently approve their own work")
            decision = values.get("decision", "accepted")
            decision = "rejected" if decision == "changes_requested" else decision
            if decision not in {"accepted", "rejected"}:
                raise Validation("Review decision must be accepted or rejected")
            if decision == "accepted":
                if kind == "quantity":
                    if not subject.get("evidence_note") or not subject.get("design_revision"):
                        raise Validation("Quantity acceptance requires evidence and a design revision")
                elif kind == "item":
                    children = [q for q in detail["quantities"] if q["item_id"] == sid]
                    if not children or any(q["review_status"] != "accepted" for q in children):
                        raise Validation("Accept current quantity revisions before their item")
                    if any(f["item_id"] == sid and f["status"] != "resolved" for f in detail["findings"]):
                        raise Validation("Resolve current item findings before item acceptance")
                elif kind == "cost":
                    if not (subject.get("basis_note") or subject.get("basis")):
                        raise Validation("Cost acceptance requires a documented basis")
                elif kind == "discipline":
                    children = [v for v in detail["items"] + detail["cost_components"] if v["discipline"] == sid]
                    if not children or any(v["review_status"] != "accepted" for v in children):
                        raise Validation("Accept current item and cost revisions before the discipline")
            review = {"id": _id(), "kind": kind, "subject_id": sid, "revision": subject.get("revision"),
                      "fingerprint": subject["fingerprint"], "decision": decision, "comment": str(values.get("comment", "")),
                      "reviewer_id": user["id"], "created_at": _now()}
            connection.execute("INSERT INTO reviews VALUES (?,?,?,?,?,?,?,?,?,?)",
                               (review["id"], pid, kind, sid, review["revision"], review["fingerprint"], decision, review["comment"], user["id"], review["created_at"]))
            self._touch(connection, pid, user, "review_recorded", sid, review)
            return review

    @staticmethod
    def _documents(item):
        missing = [key for key in ("specification", "price_basis") if not isinstance(item.get(key), str) or not item[key].strip()]
        justification = item.get("justification")
        if isinstance(justification, dict):
            for key in ("reason", "benefit", "measurement_payment", "supporting_references"):
                if not isinstance(justification.get(key), str) or not justification[key].strip():
                    missing.append(f"justification.{key}")
        else:
            missing.append("justification")
        return missing

    def disposition(self, pid, actor, values):
        with self._mutation(pid, actor, ("Engineer", "Reviewer", "Administrator")) as (connection, user, _):
            fid = _required(values, "finding_id")
            detail = self._detail(connection, pid)
            finding = next((f for f in detail["findings"] if f["id"] == fid), None)
            if finding is None:
                raise Conflict("Finding is no longer active; reload current findings")
            if values.get("fingerprint") != finding["fingerprint"]:
                raise Conflict("Finding evidence changed; reload the current revision")
            item = next(i for i in detail["items"] if i["id"] == finding["item_id"])
            resolution = values.get("resolution", "resolved")
            if resolution not in {"submitted", "resolved"}:
                raise Validation("resolution must be submitted or resolved")
            if resolution == "resolved":
                if user["role"] not in {"Reviewer", "Administrator"} or user["id"] in self._authors(connection, pid, [item["id"]]):
                    raise Forbidden("Independent reviewer must resolve a finding")
            reason = values.get("reason")
            if not isinstance(reason, str) or not reason.strip():
                raise Validation("A documented reason is required")
            _required(values, "evidence")
            decision = values.get("decision") or values.get("reason_code") or "accepted"
            decision = {"engineering_judgment": "accepted", "documentation_completed": "accepted", "separate_payment": "separately_paid"}.get(decision, decision)
            allowed = {"accepted", "applicable", "not_applicable", "included_elsewhere", "included", "excluded", "incidental", "separately_paid"}
            if decision not in allowed:
                raise Validation("Unknown finding decision")
            if resolution == "resolved":
                if values.get("external_approval_required") is True:
                    _required({"approval_reference": values.get("external_approval_reference") or values.get("approval_reference")}, "approval_reference")
                    _required({"approval_evidence": values.get("external_approval_evidence") or values.get("approval_evidence")}, "approval_evidence")
                missing = list(finding["details"].get("missing_fields", []))
                if finding["key"] == "custom-docs" or (finding["key"] == "proprietary-applicability" and decision != "not_applicable"):
                    missing += self._documents(item)
                if missing:
                    raise Validation("Mandatory documentation is incomplete: " + ", ".join(sorted(set(missing))))
                if finding["severity"] == "recommendation" and decision in {"included_elsewhere", "included", "incidental"}:
                    paying = values.get("paying_item_id") or values.get("paying_item_reference")
                    if not paying or not any(i["id"] == paying for i in detail["items"]):
                        raise Validation("Included or incidental scope requires a current paying item reference")
            data = {**values, "decision": decision, "reason": reason.strip(), "resolution": resolution,
                    "item_revision": item["revision"], "specification_hash": _hash(item.get("specification", ""))}
            result = {**data, "id": _id(), "actor_id": user["id"], "created_at": _now()}
            connection.execute("INSERT INTO dispositions VALUES (?,?,?,?,?,?,?,?,?)",
                               (result["id"], pid, item["id"], fid, finding["fingerprint"], resolution, _json(data), user["id"], result["created_at"]))
            self._touch(connection, pid, user, "finding_disposition", item["id"], result)
            return result

    @staticmethod
    def _release_row(row):
        return {"id": row["id"], "project_version": row["project_version"], "version": row["project_version"], "idempotency_key": row["idempotency_key"],
                "snapshot": json.loads(row["snapshot"]), "snapshot_hash": row["snapshot_hash"],
                "actor_id": row["actor_id"], "created_at": row["created_at"], "created": row["created_at"]}

    def release(self, pid, actor, values):
        with self._mutation(pid, actor) as (connection, user, project):
            key = _required(values, "idempotency_key")
            existing = connection.execute("SELECT * FROM releases WHERE project_id=? AND idempotency_key=?", (pid, key)).fetchone()
            if existing:
                return self._release_row(existing)
            if values.get("expected_version") != project["version"]:
                raise Conflict("Project changed before release; reload the current version")
            snapshot = self._detail(connection, pid)
            if not snapshot["readiness"]["ready"]:
                raise Validation("Release requires no blocking findings, pending recommendations or pending current reviews")
            snapshot["releases"] = [{key: value for key, value in release.items() if key != "snapshot"} for release in snapshot["releases"]]
            result = {"id": _id(), "project_version": project["version"], "idempotency_key": key, "snapshot": snapshot,
                      "snapshot_hash": _hash(snapshot), "actor_id": user["id"], "created_at": _now()}
            result.update({"version": result["project_version"], "created": result["created_at"]})
            connection.execute("INSERT INTO releases VALUES (?,?,?,?,?,?,?,?)",
                               (result["id"], pid, project["version"], key, _json(snapshot), result["snapshot_hash"], user["id"], result["created_at"]))
            self._touch(connection, pid, user, "release_created", result["id"], {"snapshot_hash": result["snapshot_hash"], "project_version": project["version"]})
            return result

    @staticmethod
    def _import_row(row):
        data = json.loads(row["data"])
        data.pop("original_base64", None)
        return {**data, "id": row["id"], "filename": row["filename"], "design_revision": row["design_revision"],
                "source_hash": row["source_hash"], "state": row["state"], "status": row["state"], "record_count": len(data.get("records", [])),
                "created_by": row["created_by"], "created_at": row["created_at"]}

    def stage_import(self, pid, actor, values):
        filename = _required(values, "filename")
        design_revision = _required(values, "design_revision")
        text = values.get("text")
        if not isinstance(text, str) or len(text.encode("utf-8")) > 10 * 1024 * 1024:
            raise Validation("Import text is required and must be at most 10 MiB")
        parsed = parse_quantity_csv(text, values.get("mapping"))
        if values.get("original_base64"):
            try:
                original = base64.b64decode(values["original_base64"], validate=True)
            except (ValueError, TypeError, binascii.Error):
                raise Validation("Original source must be valid base64") from None
            if len(original) > 10 * 1024 * 1024:
                raise Validation("Original source is larger than 10 MiB")
            parsed["original_base64"] = values["original_base64"]
        else:
            original = text.encode("utf-8")
        source_hash = hashlib.sha256(original).hexdigest()
        parsed["normalized_hash"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
        with self._mutation(pid, actor) as (connection, user, _):
            existing = connection.execute("SELECT * FROM imports WHERE project_id=? AND source_hash=? AND design_revision=?", (pid, source_hash, design_revision)).fetchone()
            if existing:
                return self._import_row(existing)
            iid = _id()
            connection.execute("INSERT INTO imports VALUES (?,?,?,?,?,?,?,?,?,?)",
                               (iid, pid, source_hash, design_revision, filename, text, _json(parsed), "staged", user["id"], _now()))
            source = {"name": filename, "authority": "Project design export", "version": design_revision,
                      "verified": False, "source_hash": source_hash, "import_id": iid, "original_filename": filename}
            connection.execute("INSERT INTO sources VALUES (?,?,?,?,?,?)", (iid, pid, filename, _json(source), user["id"], _now()))
            self._touch(connection, pid, user, "import_staged", iid, {"source_hash": source_hash, "design_revision": design_revision})
            return self._import_row(self._one(connection, "SELECT * FROM imports WHERE id=?", (iid,)))

    def import_source(self, pid, iid):
        with self.db.read() as connection:
            return self._one(connection, "SELECT source_text FROM imports WHERE id=? AND project_id=?", (iid, pid), "Import not found")["source_text"]

    def import_original(self, pid, iid):
        with self.db.read() as connection:
            row = self._one(connection, "SELECT * FROM imports WHERE id=? AND project_id=?", (iid, pid), "Import not found")
            data = json.loads(row["data"])
            original = base64.b64decode(data["original_base64"]) if data.get("original_base64") else row["source_text"].encode("utf-8")
            suffix = Path(row["filename"]).suffix.lower()
            mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" if suffix in {".xlsx", ".xlsm"} else "text/csv; charset=utf-8"
            return {"bytes": original, "filename": row["filename"], "mime_type": mime, "sha256": row["source_hash"]}

    def apply_import(self, pid, iid, actor, values):
        with self._mutation(pid, actor) as (connection, user, project):
            row = self._one(connection, "SELECT * FROM imports WHERE id=? AND project_id=?", (iid, pid), "Import not found")
            if row["state"] != "staged":
                raise Conflict("This source was already applied")
            if "expected_version" in values and values["expected_version"] != project["version"]:
                raise Conflict("Project changed before import application")
            mode = values.get("mode")
            if mode not in {"replace", "supplement"}:
                raise Validation("Import mode must be replace or supplement")
            reason = _required(values, "reason")
            parsed = json.loads(row["data"])
            if parsed["errors"] or not parsed["records"]:
                raise Validation("Correct import row errors before applying this source")
            records = parsed["records"]
            identities = [record["source_id"] for record in records]
            if len(set(identities)) != len(identities):
                raise Validation("Duplicate source IDs cannot be applied")
            quantities = self._subjects(connection, pid, "quantity")
            items = self._subjects(connection, pid, "item")
            matches = values.get("matches", {})
            if isinstance(matches, list):
                matches = {match["source_id"]: match.get("quantity_id", match.get("subject_id")) for match in matches}
            if not isinstance(matches, dict):
                raise Validation("matches must map source_id to quantity_id")
            actions = []
            for record in records:
                existing = [q for q in quantities if q.get("source_id") == record["source_id"]]
                matched = next((q for q in quantities if q["id"] == matches.get(record["source_id"])), None)
                if matches.get(record["source_id"]) and matched is None:
                    raise Validation("Explicit import match does not identify a current quantity")
                if existing and mode == "supplement":
                    raise Conflict("Supplement would duplicate an existing source identity")
                if existing and (not matched or matched not in existing):
                    raise Validation("Replace requires an explicit match for each existing source identity")
                if matched and (mode != "replace" or matched.get("source_id") != record["source_id"]):
                    raise Validation("Replacement matches must preserve source identity")
                if matched and (record["source_id"].startswith("row:") or matched.get("synthetic_source_id")):
                    raise Validation("Synthetic CSV row IDs are not stable geometry identities; provide an export with real source IDs")
                if matched:
                    item = next(i for i in items if i["id"] == matched["item_id"])
                    if item["item_code"] != record["item_code"] or item["unit"] != record["unit"]:
                        raise Validation("Matched quantity item code and unit differ from import")
                else:
                    candidates = [i for i in items if i["item_code"] == record["item_code"] and i["unit"] == record["unit"]]
                    if len(candidates) > 1:
                        raise Validation("Ambiguous item match; resolve duplicate items before importing")
                    item = candidates[0] if candidates else None
                actions.append((record, matched, item))
            changed = []
            for record, matched, item in actions:
                if item is None:
                    candidate = next((i for i in items if i["item_code"] == record["item_code"] and i["unit"] == record["unit"]), None)
                    item = candidate or self._write_subject(connection, pid, "item", user, self._item_data({"item_code": record["item_code"],
                                              "description": record.get("description") or record["item_code"], "unit": record["unit"], "discipline": "Roadway"}))
                    if candidate is None:
                        items.append(item)
                data = {"item_id": item["id"], "label": record.get("description") or record["source_id"], "method": "manual",
                        "inputs": {"quantity": record["quantity"]}, "unit": record["unit"], "location": record.get("location", ""),
                        "phase": record.get("phase", ""), "design_revision": row["design_revision"], "source_id": record["source_id"],
                        "import_id": iid, "source_import_id": iid, "synthetic_source_id": record["source_id"].startswith("row:"),
                        "source_design_revision": row["design_revision"],
                        "source_hash": row["source_hash"], "evidence_note": f"Preserved {row['filename']} source row {record['source_id']}",
                        "change_reason": reason}
                quantity = self._write_subject(connection, pid, "quantity", user, self._quantity_data(connection, pid, data, matched), matched)
                changed.append({"quantity_id": quantity["id"], "source_id": record["source_id"], "revision": quantity["revision"]})
            parsed["application"] = {"mode": mode, "reason": reason, "matches": matches, "changed": changed,
                                     "unmatched_existing_preserved": True, "deleted_geometry_claimed": False}
            connection.execute("UPDATE imports SET state='applied',data=? WHERE id=?", (_json(parsed), iid))
            self._touch(connection, pid, user, "import_applied", iid, parsed["application"])
            return self._import_row(self._one(connection, "SELECT * FROM imports WHERE id=?", (iid,)))

    def history(self, pid, sid):
        with self.db.read() as connection:
            self._one(connection, "SELECT id FROM subjects WHERE id=? AND project_id=?", (sid, pid), "Subject not found")
            return [{"subject_id": sid, "revision": row["revision"], "data": json.loads(row["data"]), "author_id": row["author_id"], "created_at": row["created_at"]}
                    for row in connection.execute("SELECT * FROM revisions WHERE subject_id=? ORDER BY revision DESC", (sid,))]

    def sources(self):
        with self.db.read() as connection:
            return [{**json.loads(row["data"]), "id": row["id"], "project_id": row["project_id"], "name": row["name"], "created_at": row["created_at"]}
                    for row in connection.execute("SELECT * FROM sources ORDER BY created_at,name")]

    def _register_source(self, connection, actor, values):
        data = dict(values)
        if data.get("verified") and actor["role"] != "Administrator":
            raise Forbidden("Administrator must verify source authority")
        name = _required(data, "name")
        sid = data.get("id") or _id()
        if connection.execute("SELECT id FROM sources WHERE id=?", (sid,)).fetchone():
            raise Conflict("Source identity already exists; register a new immutable source revision")
        path = data.get("path") or data.get("local_path")
        if path:
            absolute = (self.repository / path).resolve() if not Path(path).is_absolute() else Path(path).resolve()
            if not absolute.is_relative_to(self.repository):
                raise Validation("Registered source files must be inside the repository")
            if not absolute.is_file():
                raise Validation("Registered source file does not exist")
            data["path"] = str(absolute.relative_to(self.repository)).replace("\\", "/")
            data["local_path"] = data["path"]
            data["sha256"] = hashlib.sha256(absolute.read_bytes()).hexdigest()
        data["verified"] = data.get("verified") is True
        if data["verified"] and not path and not data.get("url"):
            raise Validation("Verified source requires an actual file or URL reference")
        pid = data.get("project_id")
        if pid:
            self._project(connection, pid, lock=True)
        connection.execute("INSERT INTO sources VALUES (?,?,?,?,?,?)", (sid, pid, name, _json(data), actor["id"], _now()))
        if pid:
            self._touch(connection, pid, actor, "source_registered", sid, {"name": name, "sha256": data.get("sha256")})
        else:
            self._audit(connection, None, actor, "source_registered", sid, {"name": name, "sha256": data.get("sha256")})
        return {**data, "id": sid}

    def register_source(self, actor, values):
        with self.db.transaction() as connection:
            user = self._actor(connection, actor, ("Engineer", "Administrator"))
            if values.get("verified") and user["role"] != "Administrator":
                raise Forbidden("Administrator must verify source authority")
            return self._register_source(connection, user, values)

    def rules(self):
        with self.db.read() as connection:
            return self._rules(connection)

    def register_rule(self, actor, values):
        with self.db.transaction() as connection:
            user = self._actor(connection, actor, ("Administrator",))
            source_id = _required(values, "source_id")
            source = self._one(connection, "SELECT * FROM sources WHERE id=?", (source_id,), "Rule source not found")
            data = dict(values)
            data["key"] = _required(data, "key")
            data["version"] = _required(data, "version")
            data["match"] = data.get("match", data.get("predicate", {}))
            data["source"] = {**json.loads(source["data"]), "id": source_id}
            try:
                evaluate_item({"tags": []}, {"tags": []}, [], [data])
            except ValueError as exc:
                raise Validation(str(exc)) from None
            if connection.execute("SELECT id FROM rule_versions WHERE rule_key=? AND version=?", (data["key"], data["version"])).fetchone():
                raise Conflict("Rule version already exists")
            connection.execute("UPDATE rule_versions SET active=0 WHERE rule_key=?", (data["key"],))
            rid = _id()
            connection.execute("INSERT INTO rule_versions VALUES (?,?,?,?,?,?,?,?)",
                               (rid, data["key"], data["version"], source_id, _json(data), 1, user["id"], _now()))
            self._audit(connection, None, user, "rule_registered", rid, {"key": data["key"], "version": data["version"], "source_id": source_id})
            for row in connection.execute("SELECT id FROM projects ORDER BY id").fetchall():
                self._project(connection, row["id"], lock=True)
                self._touch(connection, row["id"], user, "rule_package_changed", rid, {"rule_key": data["key"]})
            return {**data, "id": rid}

    def catalog(self, query=""):
        path = self.repository / "Old" / "ECMS_0201_Items.csv"
        if not path.exists():
            return []
        results = []
        with path.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if str(query).lower() not in " ".join(row.values()).lower():
                    continue
                try:
                    unit = normalize_unit(row["UOM"])
                except ValueError:
                    unit = row["UOM"]
                results.append({"item_code": row["Item_Code"], "description": row["Description"], "unit": unit,
                                "status": row["Status"], "use_from": row["Use_From"], "use_to": row["Use_To"],
                                "source": "Old/ECMS_0201_Items.csv", "classification": "Standard"})
        return results[:500]

    def import_bids(self, actor, text, source):
        try:
            rows = parse_bid_csv(text)
        except ValueError as exc:
            raise Validation(str(exc)) from None
        with self.db.transaction() as connection:
            user = self._actor(connection, actor, ("Engineer", "Administrator"))
            source_id = source if isinstance(source, str) else source.get("id")
            if not source_id:
                source = self._register_source(connection, user, source)
                source_id = source["id"]
            self._one(connection, "SELECT id FROM sources WHERE id=?", (source_id,), "Bid source not found")
            inserted = 0
            for row in rows:
                identity = _hash([row[field] for field in ("contract_id", "bidder_id", "line_id", "item_code", "unit", "letting_date")])
                encoded = _json({**row, "source_id": source_id})
                if connection.execute("SELECT id FROM bids WHERE identity_key=? AND data=?", (identity, encoded)).fetchone():
                    continue
                connection.execute("INSERT INTO bids VALUES (?,?,?,?,?)", (_id(), source_id, identity, encoded, _now()))
                inserted += 1
            self._audit(connection, None, user, "bids_imported", source_id, {"inserted": inserted, "source_hash": hashlib.sha256(text.encode()).hexdigest()})
            return {"inserted": inserted, "duplicates_removed": len(rows) - inserted, "source_id": source_id}

    def _local_bids(self):
        path = self.repository / "Old" / "PDDownloadFile.csv"
        if not path.exists():
            return []
        observations = []
        with path.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                try:
                    date = datetime.strptime(row["Let"], "%m/%d/%Y").date().isoformat()
                    unit = normalize_unit(row["Unit of Measure"])
                except (ValueError, KeyError):
                    continue
                # Rank is explicit because this export has no named bidder.
                observations.append({"contract_id": row["Project"], "bidder_id": "export-bid-rank:" + row["Bid Rank"],
                                     "line_id": row["Item Number"], "item_code": row["Item Number"], "unit": unit,
                                     "district": row["District"], "letting_date": date, "quantity": row["Quantity"],
                                     "unit_price": row["Unit Price"], "source": "Old/PDDownloadFile.csv", "bidder_identity_available": False})
        return observations

    def price_suggestion(self, pid, item_id):
        with self.db.read() as connection:
            project = self._project(connection, pid)
            item = self._subject(connection, pid, item_id, "item")
            rows = [json.loads(row["data"]) for row in connection.execute("SELECT data FROM bids")]
        result = suggest_price(rows + self._local_bids(), item["item_code"], item["unit"], project.get("district", ""), project.get("estimate_date", ""))
        result["source_note"] = "Local bid export uses explicit bid rank identities because bidder names are absent; suggestion requires engineer and reviewer judgement."
        return result
