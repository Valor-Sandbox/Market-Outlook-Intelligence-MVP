"""Contract tests: schemas/analysis-output.schema.json is technically valid and enforceable.

Business-rule validation (e.g. probability only when stated) is Phase 3 and is not
expressible in the current JSON Schema; see docs/PHASE0_ASSESSMENT.md.
"""

import copy
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

from app.contracts.analysis_schema import load_analysis_schema, validation_errors

FIXTURES = Path(__file__).parent / "fixtures" / "analysis_output"


def _valid() -> dict[str, Any]:
    data: dict[str, Any] = json.loads((FIXTURES / "valid_full.json").read_text(encoding="utf-8"))
    return data


def test_schema_is_valid_draft_2020_12() -> None:
    schema = load_analysis_schema()
    Draft202012Validator.check_schema(schema)
    assert schema["properties"]["schema_version"] == {"const": "1.0"}


def test_full_fictional_fixture_is_valid() -> None:
    assert validation_errors(_valid()) == []


def test_minimal_insufficient_source_output_is_valid() -> None:
    minimal = {
        "schema_version": "1.0",
        "content_id": "00000000-0000-4000-8000-000000000002",
        "analysis": {
            "status": "insufficient_source",
            "content_summary": None,
            "views": [],
            "risks": [],
            "opportunities": [],
            "scenarios": [],
            "indicators_to_monitor": [],
            "not_mentioned": [],
            "limitations": ["FICTIONAL: transcript unavailable"],
        },
    }
    assert validation_errors(minimal) == []


def _set(path: list[Any], value: Any) -> Callable[[dict[str, Any]], None]:
    def mutate(doc: dict[str, Any]) -> None:
        node: Any = doc
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = value

    return mutate


def _delete(path: list[Any]) -> Callable[[dict[str, Any]], None]:
    def mutate(doc: dict[str, Any]) -> None:
        node: Any = doc
        for key in path[:-1]:
            node = node[key]
        del node[path[-1]]

    return mutate


VIEW = ["analysis", "views", 0]

NEGATIVE_CASES = {
    "view_without_evidence": _set([*VIEW, "evidence"], []),
    "risk_without_evidence": _set(["analysis", "risks", 0, "evidence"], []),
    "scenario_without_evidence": _set(["analysis", "scenarios", 0, "evidence"], []),
    "indicator_without_evidence": _set(["analysis", "indicators_to_monitor", 0, "evidence"], []),
    "unknown_direction": _set([*VIEW, "direction"], "bullish"),
    "unknown_epistemic_type": _set([*VIEW, "epistemic_type"], "RUMOUR"),
    "conviction_missing_provenance": _delete([*VIEW, "provenance", "conviction"]),
    "confidence_above_one": _set([*VIEW, "extraction_confidence"], 1.2),
    "probability_above_one": _set(["analysis", "risks", 0, "probability"], 1.5),
    "invalid_content_uuid": _set(["content_id"], "not-a-uuid"),
    "invalid_segment_uuid": _set([*VIEW, "evidence", 0, "segment_id"], "seg-1"),
    "invalid_source_url": _set([*VIEW, "evidence", 0, "source_url"], "not a uri"),
    "empty_quote": _set([*VIEW, "evidence", 0, "quote"], ""),
    "unexpected_property": _set([*VIEW, "sentiment_score"], 0.9),
    "missing_not_mentioned": _delete(["analysis", "not_mentioned"]),
    "wrong_schema_version": _set(["schema_version"], "2.0"),
    "invalid_execution_timestamp": _set(["execution", "started_at"], "yesterday"),
}


@pytest.mark.parametrize("case", sorted(NEGATIVE_CASES))
def test_invalid_outputs_are_rejected(case: str) -> None:
    doc = copy.deepcopy(_valid())
    NEGATIVE_CASES[case](doc)
    errors = validation_errors(doc)
    assert errors, f"{case} should have been rejected"
