from __future__ import annotations

from enum import Enum
from typing import Any


class TruthValue(str, Enum):
    SUPPORTED_BY_ALLEGATION = "SUPPORTED_BY_ALLEGATION"
    CONTRADICTED_BY_AVAILABLE_INFORMATION = "CONTRADICTED_BY_AVAILABLE_INFORMATION"
    UNKNOWN = "UNKNOWN"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    REQUIRES_QUALIFIED_INTERPRETATION = "REQUIRES_QUALIFIED_INTERPRETATION"


def evaluate_rule(rule: dict[str, Any], facts: dict[str, dict[str, Any]]) -> dict[str, Any]:
    operator = rule.get("operator", "FACT")
    if operator == "FACT":
        key = rule["fact_key"]
        fact = facts.get(key)
        if not fact:
            value = TruthValue.UNKNOWN
            spans = []
        else:
            value = TruthValue(fact.get("value", TruthValue.UNKNOWN))
            spans = fact.get("spans", [])
        return {"rule_id": rule.get("rule_id"), "value": value.value, "spans": spans, "source_reference": rule.get("source_reference")}
    children = [evaluate_rule(child, facts) for child in rule.get("children", [])]
    values = [TruthValue(item["value"]) for item in children]
    if operator == "AND":
        if TruthValue.CONTRADICTED_BY_AVAILABLE_INFORMATION in values:
            value = TruthValue.CONTRADICTED_BY_AVAILABLE_INFORMATION
        elif values and all(item == TruthValue.SUPPORTED_BY_ALLEGATION for item in values):
            value = TruthValue.SUPPORTED_BY_ALLEGATION
        elif TruthValue.REQUIRES_QUALIFIED_INTERPRETATION in values:
            value = TruthValue.REQUIRES_QUALIFIED_INTERPRETATION
        else:
            value = TruthValue.UNKNOWN
    elif operator == "OR":
        if TruthValue.SUPPORTED_BY_ALLEGATION in values:
            value = TruthValue.SUPPORTED_BY_ALLEGATION
        elif values and all(item == TruthValue.CONTRADICTED_BY_AVAILABLE_INFORMATION for item in values):
            value = TruthValue.CONTRADICTED_BY_AVAILABLE_INFORMATION
        else:
            value = TruthValue.UNKNOWN
    elif operator == "NOT":
        if len(values) != 1:
            raise ValueError("NOT requires exactly one child")
        value = {
            TruthValue.SUPPORTED_BY_ALLEGATION: TruthValue.CONTRADICTED_BY_AVAILABLE_INFORMATION,
            TruthValue.CONTRADICTED_BY_AVAILABLE_INFORMATION: TruthValue.SUPPORTED_BY_ALLEGATION,
        }.get(values[0], values[0])
    else:
        raise ValueError(f"unsupported rule operator: {operator}")
    return {"rule_id": rule.get("rule_id"), "operator": operator, "value": value.value, "children": children, "source_reference": rule.get("source_reference")}


def validate_rule(rule: dict[str, Any]) -> list[str]:
    errors = []
    operator = rule.get("operator", "FACT")
    if operator not in {"FACT", "AND", "OR", "NOT"}:
        errors.append(f"unsupported operator {operator}")
    if operator == "FACT" and not rule.get("fact_key"):
        errors.append("FACT requires fact_key")
    if not rule.get("source_reference"):
        errors.append("every rule requires source_reference")
    for child in rule.get("children", []):
        errors.extend(validate_rule(child))
    return errors

