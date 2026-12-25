#!/usr/bin/env python3
"""Write a fail-closed, source-linked ledger for fresh replay row differences."""

from __future__ import annotations

import argparse
from collections.abc import Iterator
from datetime import date, datetime
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any

REPOSITORY = Path(__file__).resolve().parents[1]

CLOCK_FIELDS = {"create_date", "update_date"}
EER_SOURCE = [
    "backend/lcfs/db/migrations/versions/" "2025-01-20-14-40_ec826b9226df.py:737"
]
YEAR_SOURCES = [
    "backend/lcfs/db/migrations/versions/" "2026-03-03-12-00_f3b1b9f03c9a.py:128-136",
    "backend/lcfs/db/migrations/versions/" "2026-06-03-13-00_d3e4f5a6b7c8.py:31-49",
]
AUDIT_CLOCK_SOURCE = ["backend/lcfs/db/migrations/baseline_assets/schema.sql:447-495"]


class VarianceError(RuntimeError):
    pass


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"))


def hash_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def leaf_differences(
    left: Any, right: Any, path: tuple[str, ...] = ()
) -> Iterator[tuple[tuple[str, ...], Any, Any]]:
    if isinstance(left, dict) and isinstance(right, dict):
        if left.keys() != right.keys():
            for key in sorted(left.keys() ^ right.keys()):
                yield path + (str(key),), left.get(key), right.get(key)
            return
        for key in left:
            yield from leaf_differences(left[key], right[key], path + (str(key),))
    elif isinstance(left, list) and isinstance(right, list):
        if len(left) != len(right):
            yield path, left, right
            return
        for index, (left_value, right_value) in enumerate(zip(left, right)):
            yield from leaf_differences(left_value, right_value, path + (str(index),))
    elif left != right:
        yield path, left, right


def primary_keys(schema: str) -> dict[str, tuple[str, ...]]:
    pattern = re.compile(
        r"ALTER TABLE ONLY (?P<relation>[A-Za-z0-9_.\"]+)\s+"
        r"ADD CONSTRAINT [A-Za-z0-9_.\"]+ PRIMARY KEY "
        r"\((?P<columns>[^)]+)\);"
    )
    result: dict[str, tuple[str, ...]] = {}
    for match in pattern.finditer(schema):
        relation = match["relation"].replace('"', "")
        columns = tuple(
            column.strip().replace('"', "") for column in match["columns"].split(",")
        )
        if relation in result:
            raise VarianceError(f"{relation}: multiple primary keys in schema")
        result[relation] = columns
    return result


def stable_records(
    rows: list[str], relation: str, primary_key: tuple[str, ...] | None
) -> dict[str, dict[str, Any]]:
    parsed = [json.loads(row) for row in rows]
    if primary_key is None:
        if not parsed:
            return {}
        raise VarianceError(f"{relation}: captured rows lack a schema primary key")
    records: dict[str, dict[str, Any]] = {}
    for record in parsed:
        if any(column not in record for column in primary_key):
            raise VarianceError(f"{relation}: row lacks primary-key column")
        key = canonical([record[column] for column in primary_key])
        if key in records:
            raise VarianceError(f"{relation}: duplicate primary key {key}")
        records[key] = record
    return records


def parse_timestamp(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def parse_date(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def year_role(year: int, activation_year: int) -> str:
    return "BCeID" if year >= activation_year else "IDIR"


def classify(
    relation: str,
    row: dict[str, Any],
    path: tuple[str, ...],
    before: Any,
    after: Any,
    replay_year: int,
    historical_year: int,
) -> tuple[str, list[str]]:
    leaf = path[-1] if path else ""
    if leaf in CLOCK_FIELDS:
        if not parse_timestamp(before) or not parse_timestamp(after):
            raise VarianceError(f"{relation} {path}: non-timestamp {leaf} difference")
        return "replay_clock", AUDIT_CLOCK_SOURCE if path else []

    if leaf == "effective_date":
        if not parse_date(before) or not parse_date(after):
            raise VarianceError(f"{relation} {path}: invalid effective_date clock")
        is_eer_row = relation == "public.energy_effectiveness_ratio"
        is_eer_audit = (
            relation == "public.audit_log"
            and row.get("table_name") == "energy_effectiveness_ratio"
        )
        if is_eer_row or is_eer_audit:
            return "current_date_seed", EER_SOURCE

    if relation == "public.audit_log" and row.get("table_name") == "report_opening":
        payload = row.get("new_values") or row.get("old_values") or {}
        compliance_year = payload.get("compliance_year")
        if not isinstance(compliance_year, int):
            raise VarianceError(
                f"{relation} {path}: report_opening audit lacks compliance_year"
            )
        if leaf == "create_supplemental_enabled":
            expected = (
                compliance_year >= replay_year,
                compliance_year >= historical_year,
            )
            if (before, after) != expected:
                raise VarianceError(
                    f"{relation} {path}: unexpected year-dependent boolean pair"
                )
            return "year_dependent_report_opening_flag", YEAR_SOURCES
        if leaf == "supplemental_report_role":
            expected = (
                year_role(compliance_year, replay_year),
                year_role(compliance_year, historical_year),
            )
            if (before, after) != expected:
                raise VarianceError(
                    f"{relation} {path}: unexpected year-dependent role pair"
                )
            return "year_dependent_report_opening_role", YEAR_SOURCES

    raise VarianceError(f"{relation} {path}: unexplained row difference")


def review(
    before: Path, after: Path, replay_year: int, historical_year: int
) -> dict[str, Any]:
    before_rows = json.loads((before / "rows.json").read_text(encoding="utf-8"))
    after_rows = json.loads((after / "rows.json").read_text(encoding="utf-8"))
    if before_rows.keys() != after_rows.keys():
        raise VarianceError("captured relation sets differ")
    if (before / "sequence-state.json").read_bytes() != (
        after / "sequence-state.json"
    ).read_bytes():
        raise VarianceError("sequence states differ")
    before_primary_keys = primary_keys(
        (before / "schema.sql").read_text(encoding="utf-8")
    )
    after_primary_keys = primary_keys(
        (after / "schema.sql").read_text(encoding="utf-8")
    )
    if before_primary_keys != after_primary_keys:
        raise VarianceError("captured primary-key definitions differ")

    variances: list[dict[str, Any]] = []
    changed_relations = 0
    for relation in sorted(before_rows):
        relation_primary_key = before_primary_keys.get(relation)
        if relation_primary_key is None:
            if before_rows[relation] != after_rows[relation]:
                raise VarianceError(
                    f"{relation}: changed rows lack a schema primary key"
                )
            continue
        before_records = stable_records(
            before_rows[relation], relation, relation_primary_key
        )
        after_records = stable_records(
            after_rows[relation], relation, relation_primary_key
        )
        if before_records.keys() != after_records.keys():
            raise VarianceError(f"{relation}: missing, duplicate or changed stable IDs")
        if before_rows[relation] == after_rows[relation]:
            continue
        changed_relations += 1
        for stable_id in sorted(before_records):
            left = before_records[stable_id]
            right = after_records[stable_id]
            if left == right:
                continue
            for path, old, new in leaf_differences(left, right):
                classification, sources = classify(
                    relation,
                    left,
                    path,
                    old,
                    new,
                    replay_year,
                    historical_year,
                )
                variances.append(
                    {
                        "relation": relation,
                        "stable_id": dict(
                            zip(
                                relation_primary_key,
                                json.loads(stable_id),
                            )
                        ),
                        "path": "/" + "/".join(path),
                        "classification": classification,
                        "before": old,
                        "after": new,
                        "sources": sources,
                    }
                )
    return {
        "replay_utc_year": replay_year,
        "historical_utc_year": historical_year,
        "capture_sha256": {
            "before": hash_file(before / "rows.json"),
            "after": hash_file(after / "rows.json"),
        },
        "sequence_state_sha256": hash_file(before / "sequence-state.json"),
        "sequence_states_identical": True,
        "changed_relations": changed_relations,
        "variance_count": len(variances),
        "variances": variances,
    }


def reject_git_worktree(path: Path, label: str) -> None:
    resolved = path.resolve()
    for parent in (resolved, *resolved.parents):
        if (parent / ".git").exists():
            raise VarianceError(
                f"{label} must remain outside every Git worktree: {path}"
            )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--replay-utc-year", type=int, required=True)
    parser.add_argument("--historical-utc-year", type=int, required=True)
    args = parser.parse_args()

    for capture in (args.before, args.after):
        reject_git_worktree(capture.resolve(), "capture")
    reject_git_worktree(args.ledger.resolve().parent, "ledger")
    if not args.ledger.parent.is_dir():
        raise VarianceError(f"ledger parent must already exist: {args.ledger.parent}")

    ledger = review(
        args.before.resolve(),
        args.after.resolve(),
        args.replay_utc_year,
        args.historical_utc_year,
    )
    descriptor = os.open(
        args.ledger,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL,
        0o600,
    )
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        json.dump(ledger, stream, sort_keys=True, indent=2)
        stream.write("\n")
    print(
        f"Reviewed {ledger['variance_count']} variances across "
        f"{ledger['changed_relations']} relations; sequence states are identical. "
        f"Restricted ledger: {args.ledger}"
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except VarianceError as error:
        raise SystemExit(f"Replay variance review failed: {error}") from error
