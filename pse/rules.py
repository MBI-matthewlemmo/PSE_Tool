"""Deterministic workflow findings and explicitly unverified engineering examples.

Nothing in the built-in package asserts a PennDOT requirement. Authoritative
rules require source-backed configuration and applicability review.
"""
from __future__ import annotations

import re
from copy import deepcopy


_WORKFLOW_SOURCE = {"type": "workflow_example", "title": "PSE companion review workflow", "verified": False}
_ENGINEERING_SOURCE = {"type": "engineering_example", "title": "Unverified engineering example; validate against applicable sources", "verified": False}
_PROPRIETARY_PATTERN = r"\b(?:proprietary|sole[\s-]+source|brand[\s-]+name|patented|exclusive[\s-]+supplier)\b|[®™]"


def _finding(key, title, severity, basis, required_action, details, source=None):
    return {"key": key, "title": title, "severity": severity, "basis": basis,
            "source": deepcopy(source or _ENGINEERING_SOURCE), "required_action": required_action, "details": details}


def _tags(value):
    if value is None:
        return set()
    if not isinstance(value, list) or any(not isinstance(tag, str) for tag in value):
        raise ValueError("tags must be a list of strings")
    return {tag.strip().lower() for tag in value if tag.strip()}


def _regex(pattern, text, *, configured=True):
    if not isinstance(pattern, str) or len(pattern) > 512:
        raise ValueError("Configured regex must be a string of at most 512 characters")
    if configured:
        # Python's re engine has no timeout. Keep externally configured
        # expressions linear: literals, boundaries, character classes,
        # alternation and anchors; no groups, quantifiers or backreferences.
        escaped, in_class = False, False
        for char in pattern:
            if escaped:
                if char.isdigit():
                    raise ValueError("Configured regex cannot contain backreferences")
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == "[":
                in_class = True
            elif char == "]":
                in_class = False
            elif not in_class and char in "()*+?{}":
                raise ValueError("Configured regex cannot contain groups or quantifiers")
    try:
        compiled = re.compile(pattern, flags=re.IGNORECASE)
    except re.error as exc:
        raise ValueError(f"Invalid configured regex: {exc}") from None
    return [match.group(0) for match in compiled.finditer(text)]


def _matches(item, project, match):
    if not isinstance(match, dict) or not match:
        raise ValueError("Configured rule requires explicit match criteria")
    allowed = {"item_code", "item_codes", "classification", "tags", "project_tags", "description_regex"}
    if set(match) - allowed:
        raise ValueError("Configured rule contains unsupported match criteria")
    if "item_code" in match and item.get("item_code") != match["item_code"]:
        return False
    if "item_codes" in match:
        if not isinstance(match["item_codes"], list):
            raise ValueError("item_codes match must be a list")
        if item.get("item_code") not in match["item_codes"]:
            return False
    if "classification" in match and str(item.get("classification", "")).lower() != str(match["classification"]).lower():
        return False
    if "tags" in match and not (_tags(match["tags"]) & _tags(item.get("tags"))):
        return False
    if "project_tags" in match and not (_tags(match["project_tags"]) & _tags(project.get("tags"))):
        return False
    if "description_regex" in match and not _regex(match["description_regex"], str(item.get("description", ""))):
        return False
    return True


def _reviewed_proprietary(item):
    decision = item.get("proprietary_decision") or {}
    if not isinstance(decision, dict):
        return False
    applicability = decision.get("applicability")
    reviewed = decision.get("status") == "reviewed" and bool(decision.get("reviewer"))
    justification = decision.get("justification")
    supported = isinstance(justification, str) and bool(justification.strip())
    if applicability == "not_applicable":
        return reviewed and supported
    if applicability == "applicable":
        return reviewed and supported and bool(str(item.get("specification") or "").strip()) and bool(str(item.get("justification") or "").strip())
    return False


def _relationship(item, relation, related_items, key=None, source=None, basis=None, title=None, action=None):
    if not isinstance(relation, dict):
        raise ValueError("Each explicit relationship must be an object")
    target_id = relation.get("item_id")
    target_code = relation.get("item_code", relation.get("target_item_code"))
    if not target_id and not target_code:
        raise ValueError("Relationship requires item_id or item_code")
    kind = relation.get("kind", relation.get("relationship", "associated"))
    if kind not in {"associated", "incidental", "related", "separately_paid"}:
        raise ValueError("Unsupported relationship kind")
    present = [row for row in related_items if row.get("id") != item.get("id") and (row.get("id") == target_id if target_id else row.get("item_code") == target_code)]
    details = {"target_item_code": target_code, "target_item_id": target_id, "relationship": kind,
               "already_present": bool(present), "matching_item_ids": [row.get("id") for row in present],
               "decision": "review_required", "reason": relation.get("reason", ""), "auto_add": False}
    target = target_code or target_id
    target_key = target_id or target_code
    return _finding(key or f"related:{kind}:{target_key}", title or f"Review {kind} scope for {target}", "recommendation",
                    basis or "Unverified engineering example from an explicit relationship; verify payment boundaries against applicable specification evidence.",
                    action or "Record an included, excluded, incidental, or separately paid decision with source evidence. Confirm existing quantities before adding a paid item.",
                    details, source)


def evaluate_item(item: dict, project: dict, related_items: list[dict], rule_package: list[dict] | None = None) -> list[dict]:
    """Return findings without modifying items or recording approvals.

    Custom documentation remains a finding for the workflow to resolve against
    the item's current revision. Reviewed proprietary evidence is a candidate
    filter; callers must persist and authorize that review independently.
    """
    if not isinstance(item, dict) or not isinstance(project, dict) or not isinstance(related_items, list) or any(not isinstance(row, dict) for row in related_items):
        raise ValueError("Rules require item/project objects and a related_items list")
    if rule_package is not None and (not isinstance(rule_package, list) or any(not isinstance(rule, dict) for rule in rule_package)):
        raise ValueError("rule_package must be a list of rule objects")
    findings = []
    classification = str(item.get("classification", "standard")).strip().lower()
    if classification in {"custom", "modified"}:
        missing = [name for name in ("specification", "justification", "price_basis") if not item.get(name) or not str(item[name]).strip()]
        findings.append(_finding("custom-docs", "Review custom or modified item documentation", "blocking",
                                 "Companion workflow example: complete documents and an independent reviewed disposition are required; no PennDOT clause is asserted.",
                                 "Attach specification, justification and price basis, then record an authorized reviewed disposition for this item revision.",
                                 {"classification": classification, "missing_fields": missing, "requires_review": True}, _WORKFLOW_SOURCE))
    text = "\n".join(str(item.get(name) or "") for name in ("description", "specification", "justification"))
    candidates = _regex(_PROPRIETARY_PATTERN, text, configured=False)
    if candidates and not _reviewed_proprietary(item):
        findings.append(_finding("proprietary-applicability", "Review possible proprietary item applicability", "blocking",
                                 "Unverified textual candidate; a regex match is not an official requirement or an applicability determination.",
                                 "Have an authorized reviewer document applicable or not applicable with evidence; if applicable, review specification and justification.",
                                 {"matches": list(dict.fromkeys(candidates)), "requires_review": True, "candidate_only": True}, _WORKFLOW_SOURCE))
    relations = item.get("relationships", [])
    if not isinstance(relations, list):
        raise ValueError("relationships must be a list")
    for relation in relations:
        findings.append(_relationship(item, relation, related_items))
    # Only explicit tags trigger the examples. Descriptions never manufacture
    # associated paid items or assumed official item numbers.
    if _tags(item.get("tags")) & {"paving", "asphalt"}:
        findings.append(_finding("paving-scope", "Review paving scope and incidental boundaries", "recommendation",
                                 "Unverified engineering example: a paving tag suggests checking preparation, course limits, interfaces and included work against actual project sources.",
                                 "Review plan/specification payment limits and record whether associated work is included, incidental, excluded, or separately paid.",
                                 {"trigger": "explicit paving/asphalt tag", "auto_add": False}))
        findings.append(_finding("paving-index", "Review paving index scenario applicability", "recommendation",
                                 "Unverified engineering example: an index sensitivity scenario may be useful; this does not establish eligibility or a contract adjustment requirement.",
                                 "Confirm contract/source applicability, eligible cost and dated index evidence before using a scenario; retain the unadjusted estimate basis.",
                                 {"trigger": "explicit paving/asphalt tag", "requires_supplied_indices": True}))
    seen_keys = set()
    for rule in rule_package or []:
        key = rule.get("key")
        if not isinstance(key, str) or not key.strip() or key in seen_keys:
            raise ValueError("Configured rule keys must be nonempty and unique")
        seen_keys.add(key)
        rule_type = rule.get("type", "recommendation")
        if rule_type not in {"related", "incidental", "proprietary", "recommendation", "requirement"}:
            raise ValueError("Unsupported configured rule type")
        # Validate regex even if another criterion fails, so bad packages cannot
        # remain latent until an item happens to match.
        match = rule.get("match", {})
        if isinstance(match, dict) and "description_regex" in match:
            _regex(match["description_regex"], "")
        source = rule.get("source") or _ENGINEERING_SOURCE
        if not isinstance(source, dict):
            raise ValueError("Configured source must be an object")
        source = deepcopy(source)
        source["verified"] = source.get("verified") is True
        if source["verified"] and not any(source.get(field) for field in ("id", "path", "url")):
            raise ValueError("Verified rule source requires an evidence id, path or URL")
        if rule.get("severity", "recommendation") not in {"blocking", "recommendation"}:
            raise ValueError("Configured severity must be blocking or recommendation")
        if rule_type in {"related", "incidental"} and not (rule.get("target_item_code") or rule.get("target_item_id")):
            raise ValueError("Configured relationship requires a target item code or id")
        if not _matches(item, project, match):
            continue
        basis = str(rule.get("basis") or "Unverified configured engineering example; validate applicability and source evidence.")
        if not source["verified"] and "unverified" not in basis.lower():
            basis = "Unverified configuration: " + basis
        title = str(rule.get("title") or "Review configured rule applicability")
        action = str(rule.get("required_action") or "Review applicability and record a source-backed disposition.")
        if rule_type in {"related", "incidental"}:
            relation = {"target_item_code": rule.get("target_item_code"), "item_id": rule.get("target_item_id"), "relationship": rule.get("relationship", "incidental" if rule_type == "incidental" else "associated"), "reason": rule.get("reason", "")}
            findings.append(_relationship(item, relation, related_items, key, source, basis, title, action))
        elif rule_type == "proprietary":
            if not _reviewed_proprietary(item):
                findings.append(_finding(key, title, "blocking", basis, action,
                                         {"candidate_only": True, "requires_review": True, "rule_type": rule_type}, source))
        else:
            severity = rule.get("severity", "blocking" if rule_type == "requirement" else "recommendation")
            if severity not in {"blocking", "recommendation"}:
                raise ValueError("Configured severity must be blocking or recommendation")
            findings.append(_finding(key, title, severity, basis, action,
                                     {"rule_type": rule_type, "requires_applicability_review": True}, source))
    unique_findings = {}
    for finding in findings:
        previous = unique_findings.get(finding["key"])
        if previous is not None and previous != finding:
            raise ValueError(f"Conflicting findings share key: {finding['key']}")
        unique_findings[finding["key"]] = finding
    return list(unique_findings.values())
