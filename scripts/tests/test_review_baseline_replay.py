"""Fail-closed tests for fresh old-chain versus baseline variance review."""

from copy import deepcopy
import importlib.util
import json
from pathlib import Path

import pytest

REVIEWER = Path(__file__).resolve().parents[1] / "review_baseline_replay.py"
SPEC = importlib.util.spec_from_file_location("review_baseline_replay", REVIEWER)
assert SPEC and SPEC.loader
reviewer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(reviewer)


def capture(root, name, rows, sequences=None, primary_keys=None):
    path = root / name
    path.mkdir()
    (path / "rows.json").write_text(reviewer.canonical(rows) + "\n")
    (path / "sequence-state.json").write_text(
        reviewer.canonical(sequences or {"public.example_id_seq": {"last_value": 4}})
        + "\n"
    )
    primary_keys = primary_keys or {
        relation: (
            ("audit_log_id",)
            if relation == "public.audit_log"
            else ("eer_id",) if relation == "public.energy_effectiveness_ratio" else ()
        )
        for relation in rows
    }
    (path / "schema.sql").write_text(
        "\n".join(
            f"ALTER TABLE ONLY {relation}\n"
            f" ADD CONSTRAINT pk_{index} PRIMARY KEY ({', '.join(columns)});"
            for index, (relation, columns) in enumerate(primary_keys.items())
            if columns
        )
    )
    return path


def rows():
    return {
        "public.energy_effectiveness_ratio": [
            json.dumps(
                {
                    "eer_id": 45,
                    "effective_date": "2026-12-25",
                    "create_date": "2026-12-25T00:01:00+00:00",
                    "update_date": "2026-12-25T00:01:00+00:00",
                }
            )
        ],
        "public.audit_log": [
            json.dumps(
                {
                    "audit_log_id": 284,
                    "table_name": "energy_effectiveness_ratio",
                    "row_id": 45,
                    "new_values": {
                        "effective_date": "2026-12-25",
                        "create_date": "2026-12-25T00:01:00+00:00",
                    },
                    "old_values": None,
                    "delta": {},
                    "create_date": "2026-12-25T00:01:01+00:00",
                    "update_date": "2026-12-25T00:01:01+00:00",
                }
            )
        ],
    }


def test_reviews_only_source_linked_clock_and_current_date_variances(tmp_path):
    before_rows = rows()
    after_rows = deepcopy(before_rows)
    eer = json.loads(after_rows["public.energy_effectiveness_ratio"][0])
    eer["effective_date"] = "2026-12-24"
    eer["create_date"] = "2026-12-24T00:01:00+00:00"
    eer["update_date"] = "2026-12-24T00:01:00+00:00"
    after_rows["public.energy_effectiveness_ratio"] = [json.dumps(eer)]
    audit = json.loads(after_rows["public.audit_log"][0])
    audit["new_values"]["effective_date"] = "2026-12-24"
    audit["new_values"]["create_date"] = "2026-12-24T00:01:00+00:00"
    audit["create_date"] = "2026-12-24T00:01:01+00:00"
    audit["update_date"] = "2026-12-24T00:01:01+00:00"
    after_rows["public.audit_log"] = [json.dumps(audit)]

    result = reviewer.review(
        capture(tmp_path, "before", before_rows),
        capture(tmp_path, "after", after_rows),
        replay_year=2027,
        historical_year=2026,
    )

    assert result["variance_count"] == 7
    assert {item["classification"] for item in result["variances"]} == {
        "replay_clock",
        "current_date_seed",
    }


def test_reviews_exact_year_dependent_audit_values(tmp_path):
    before_rows = {
        "public.audit_log": [
            json.dumps(
                {
                    "audit_log_id": 1,
                    "table_name": "report_opening",
                    "row_id": 8,
                    "new_values": {"compliance_year": 2026},
                    "old_values": {
                        "compliance_year": 2026,
                        "supplemental_report_role": "IDIR",
                    },
                    "delta": {"create_supplemental_enabled": False},
                }
            )
        ]
    }
    after_rows = deepcopy(before_rows)
    audit = json.loads(after_rows["public.audit_log"][0])
    audit["old_values"]["supplemental_report_role"] = "BCeID"
    audit["delta"]["create_supplemental_enabled"] = True
    after_rows["public.audit_log"] = [json.dumps(audit)]

    result = reviewer.review(
        capture(tmp_path, "before", before_rows),
        capture(tmp_path, "after", after_rows),
        replay_year=2027,
        historical_year=2026,
    )

    assert result["variance_count"] == 2
    assert {item["classification"] for item in result["variances"]} == {
        "year_dependent_report_opening_flag",
        "year_dependent_report_opening_role",
    }


def test_fails_closed_on_unexplained_or_unexpected_year_value(tmp_path):
    before_rows = {"public.example": [json.dumps({"example_id": 1, "value": "a"})]}
    after_rows = deepcopy(before_rows)
    changed = json.loads(after_rows["public.example"][0])
    changed["value"] = "b"
    after_rows["public.example"] = [json.dumps(changed)]

    with pytest.raises(reviewer.VarianceError, match="unexplained row difference"):
        reviewer.review(
            capture(
                tmp_path,
                "before",
                before_rows,
                primary_keys={"public.example": ("example_id",)},
            ),
            capture(
                tmp_path,
                "after",
                after_rows,
                primary_keys={"public.example": ("example_id",)},
            ),
            replay_year=2027,
            historical_year=2026,
        )

    with pytest.raises(reviewer.VarianceError, match="sequence states differ"):
        reviewer.review(
            capture(
                tmp_path,
                "left",
                before_rows,
                primary_keys={"public.example": ("example_id",)},
            ),
            capture(
                tmp_path,
                "right",
                before_rows,
                {"public.example_id_seq": {"last_value": 5}},
                {"public.example": ("example_id",)},
            ),
            replay_year=2027,
            historical_year=2026,
        )


def test_fails_on_missing_stable_id(tmp_path):
    before_rows = {"public.clock": [json.dumps({"value": "a"})]}
    with pytest.raises(reviewer.VarianceError, match="lack a schema primary key"):
        reviewer.review(
            capture(tmp_path, "before", before_rows),
            capture(
                tmp_path,
                "after",
                {"public.clock": [json.dumps({"value": "b"})]},
            ),
            replay_year=2027,
            historical_year=2026,
        )


def test_duplicate_primary_key_fails_even_when_rows_are_unchanged(tmp_path):
    duplicate_rows = {
        "public.link": [
            json.dumps({"link_id": 1, "foreign_id": 10}),
            json.dumps({"link_id": 1, "foreign_id": 11}),
        ]
    }
    primary_keys = {"public.link": ("link_id",)}
    with pytest.raises(reviewer.VarianceError, match="duplicate primary key"):
        reviewer.review(
            capture(
                tmp_path,
                "before",
                duplicate_rows,
                primary_keys=primary_keys,
            ),
            capture(
                tmp_path,
                "after",
                duplicate_rows,
                primary_keys=primary_keys,
            ),
            replay_year=2027,
            historical_year=2026,
        )


def test_rejects_evidence_inside_any_git_worktree(tmp_path):
    other_repository = tmp_path / "other-repository"
    other_repository.mkdir()
    (other_repository / ".git").mkdir()

    with pytest.raises(reviewer.VarianceError, match="outside every Git worktree"):
        reviewer.reject_git_worktree(other_repository, "ledger")
