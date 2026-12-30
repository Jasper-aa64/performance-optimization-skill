"""Deterministic checks for runner-supplied evidence (standard library only).

Pool records are JSON objects in creation order. Store returned pools in
line_state under the runner's lease. Transitions validate declarations, never
run steps or decide whether measurements justify a promotion. Invalid records
raise ValueError. Evidence classifiers instead return explicit status strings.
"""

from __future__ import annotations

from collections import defaultdict
import hashlib
import math
from pathlib import Path
import re


_NEXT = {
    "PROPOSED": "CHECKED",
    "CHECKED": "SCREENED",
    "SCREENED": "SELECTED",
    "SELECTED": "CONFIRMED",
    "CONFIRMED": "VERIFIED",
    "VERIFIED": "LANDED",
}
_ACTIVE = set(_NEXT) | {"PENDING_PREP"}
_FINISHED = {"LANDED", "REJECTED", "PRUNED", "STALE"}
_SCOPES = {"implementation", "direction", "proxy", "resolution", "unknown", "infra"}


def _number(value):
    return type(value) is int or (type(value) is float and math.isfinite(value))


def _cost(value):
    if not _number(value) or value < 0:
        raise ValueError("expected a finite nonnegative cost")
    return value


def _identifier(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("expected a nonempty string identifier")
    return value


def _stage(row):
    if row["status"] == "PAUSED":
        if row.get("resume_from") not in _ACTIVE:
            raise ValueError("missing or invalid resume stage")
        return row["resume_from"]
    return row["status"]


def _confirmation(row):
    stage = _stage(row)
    evidence = row.get("confirmation_id")
    if stage in {"CONFIRMED", "VERIFIED", "LANDED"}:
        return _identifier(evidence)
    if evidence is not None:
        if stage in _ACTIVE:
            raise ValueError("premature confirmation")
        return _identifier(evidence)
    return None


def validate_lineage(pool: list[dict]) -> None:
    """Require unique IDs, topological order, correct depth and fresh confirmations.

    A root has depth one. Multiple parents denote fusion. A prep has at most
    one child, representing the whole two-step diff. Keep historical evidence
    IDs on closed records so they cannot be reused.
    """
    seen, confirmations, used_preps = {}, set(), set()
    advanced = set()
    for row in pool:
        key = _identifier(row.get("id"))
        base = _identifier(row.get("baseline_id"))
        if key in seen:
            raise ValueError("duplicate candidate ID")
        if row.get("status") not in _ACTIVE | _FINISHED | {"PAUSED"}:
            raise ValueError("invalid status")
        stage = _stage(row)
        if stage == "LANDED":
            if base in advanced:
                raise ValueError("two landings from the same baseline")
            advanced.add(base)
        parents = row.get("parents", [])
        if not isinstance(parents, list) or any(_identifier(p) not in seen for p in parents):
            raise ValueError("expected a list of earlier parent IDs")
        if len(set(parents)) != len(parents):
            raise ValueError("duplicate parent")
        if any(seen[p]["baseline_id"] != base for p in parents):
            raise ValueError("cross-baseline parent")
        depth = 1 + max((seen[p]["depth"] for p in parents), default=0)
        if type(row.get("depth")) is not int or row["depth"] != depth:
            raise ValueError("invalid depth")
        _cost(row.get("budget_spent", 0))

        if any(seen[p].get("prep_id") for p in parents):
            raise ValueError("cannot extend a two-step candidate")
        preps = [p for p in parents if seen[p].get("is_prep") or _stage(seen[p]) == "PENDING_PREP"]
        if preps or row.get("prep_id") is not None:
            prep_id = _identifier(row.get("prep_id"))
            if parents != [prep_id] or parents != preps or prep_id in used_preps:
                raise ValueError("prep requires one dependent combination")
            if stage not in _FINISHED and seen[prep_id]["status"] != "PENDING_PREP":
                raise ValueError("inactive prep")
            used_preps.add(prep_id)
        if row.get("is_prep") and stage not in {"PENDING_PREP", "STALE", "REJECTED", "PRUNED"}:
            raise ValueError("prep cannot advance independently")

        evidence = _confirmation(row)
        if evidence is not None:
            if evidence in confirmations:
                raise ValueError("confirmation cannot be shared")
            confirmations.add(evidence)
        seen[key] = row


def validate_two_step(prep: dict, combined: dict, *, baseline_id: str) -> dict:
    """Summarize one prep and its dependent diff, including failed attempts.

    Only the combined ID can land. 'ready' requires a verified, independently
    confirmed combination on the current baseline. Costs are per record.
    """
    base = _identifier(baseline_id)
    key = _identifier(prep.get("id"))
    dropped = (combined.get("status") in {"REJECTED", "PRUNED", "STALE"}
               and prep.get("is_prep") and prep.get("status") == combined["status"])
    if ((not dropped and prep.get("status") != "PENDING_PREP")
            or prep.get("confirmation_id") is not None
            or prep.get("baseline_id") != base or combined.get("baseline_id") != base
            or _identifier(combined.get("id")) == key or combined.get("prep_id") != key
            or combined.get("parents") != [key] or combined.get("is_prep")
            or combined.get("status") not in (set(_NEXT) | _FINISHED | {"PAUSED"})):
        raise ValueError("expected a pending prep and its complete dependent diff")
    ready = combined["status"] in {"VERIFIED", "LANDED"}
    _confirmation(combined)
    total = _cost(prep.get("budget_spent")) + _cost(combined.get("budget_spent"))
    return {"ready": ready, "budget_spent": _cost(total)}


def invalidate_stale(pool: list[dict], baseline_id: str) -> list[dict]:
    """Return a new pool after promotion. Preserve costs and old outcomes."""
    _identifier(baseline_id)
    result = []
    for row in pool:
        updated = row.copy()
        if row["baseline_id"] != baseline_id and row["status"] not in {"LANDED", "STALE"}:
            updated.update(status="STALE", previous_status=row["status"])
        result.append(updated)
    return result


def _advance(row, target, confirmation_id):
    status = row["status"]
    if status in _FINISHED:
        raise ValueError("closed candidate")
    if target == "PAUSED" and status in _ACTIVE:
        row["resume_from"] = status
    elif status == "PAUSED" and target == row["resume_from"]:
        del row["resume_from"]
    elif status == "CHECKED" and target == "PENDING_PREP":
        row["is_prep"] = True
    elif target == "STALE":
        row["previous_status"] = status
    else:
        allowed = set()
        if status in _ACTIVE:
            allowed.add("REJECTED")
        if status in _NEXT:
            allowed.add(_NEXT[status])
        if status in {"PROPOSED", "CHECKED", "SCREENED", "PENDING_PREP"}:
            allowed.add("PRUNED")
        if target not in allowed:
            raise ValueError(f"illegal transition {status} -> {target}")
    if status == "SELECTED" and target == "CONFIRMED":
        row["confirmation_id"] = _identifier(confirmation_id)
    elif confirmation_id is not None:
        raise ValueError("confirmation only allowed on selection of a fresh result")
    row["status"] = target


def transition_candidate(pool: list[dict], candidate_id: str, target: str, *,
                         baseline_id: str, slots: int, max_depth: int, budget: float,
                         cost: float = 0, other_spent: float = 0, parents=(),
                         confirmation_id: str | None = None) -> list[dict]:
    """Return an updated pool. Only PROPOSED creates an ID or takes parents.

    Budget excludes the final reserve. Charge every pool record plus external
    costs (other_spent). Pauses retain slots. A combination uses its prep's
    slot. Call invalidate_stale with the new baseline ID after landing.
    """
    validate_lineage(pool)
    for record in pool:
        _cost(record.get("budget_spent"))
    if any(type(n) is not int or n < 1 for n in (slots, max_depth)):
        raise ValueError("slots and max_depth must be positive integers")
    _identifier(baseline_id)
    _identifier(candidate_id)
    result = [record.copy() for record in pool]
    by_id = {r["id"]: r for r in result}
    if any(r["baseline_id"] == baseline_id and r["status"] == "LANDED" for r in result):
        raise ValueError("baseline has already advanced")
    if target == "PROPOSED" and candidate_id not in by_id:
        if confirmation_id is not None or not isinstance(parents, (tuple, list)):
            raise ValueError("invalid proposal")
        for parent in parents:
            origin = by_id.get(_identifier(parent))
            if not origin or origin["status"] not in (_ACTIVE - {"PROPOSED"}) | {"PRUNED"}:
                raise ValueError("ineligible exploration parent")
        depth = 1 + max((by_id[p]["depth"] for p in parents), default=0)
        row = dict(id=candidate_id, baseline_id=baseline_id, parents=list(parents),
                   depth=depth, status=target)
        if len(parents) == 1 and by_id[parents[0]]["status"] == "PENDING_PREP":
            row["prep_id"] = parents[0]
        result.append(row)
    else:
        row = by_id.get(candidate_id)
        if not row or parents or row["baseline_id"] != baseline_id:
            raise ValueError("unknown candidate, changed parents or stale baseline")
        _advance(row, target, confirmation_id)
    row["budget_spent"] = row.get("budget_spent", 0) + _cost(cost)
    validate_lineage(result)

    if row.get("prep_id"):
        prep = by_id[row["prep_id"]]
        validate_two_step(prep, row, baseline_id=baseline_id)
        if target in {"REJECTED", "PRUNED", "STALE"}:
            prep["status"] = target
    consumed = {r["prep_id"] for r in result if r.get("prep_id")}
    active = [r for r in result if r["status"] not in _FINISHED and r["id"] not in consumed]
    if len(active) > slots or any(r["depth"] > max_depth for r in active):
        raise ValueError("pool slots or depth exceeded")
    if any(r["baseline_id"] != baseline_id for r in active):
        raise ValueError("invalidate stale branches before continuing")
    if sum(r["budget_spent"] for r in result) + _cost(other_spent) > _cost(budget):
        raise ValueError("budget exceeded")
    return result


def summarize_attempts(attempts: list[dict]) -> dict:
    """Group by hypothesis and scope across branches, counting each attempt once.

    Replayed attempt IDs must agree except for the ledger timestamp.
    Use explicit nulls for unknown observations. Keep the underlying records.
    """
    fields = {"hypothesis_id", "branch_id", "expected_saving", "observed_cost",
              "failed_assumption", "failure_scope", "budget_spent",
              "revisit_condition", "evidence_ref"}
    seen, groups = {}, {}
    total = 0
    for record in attempts:
        key = _identifier(record.get("attempt_id"))
        attempt = {k: v for k, v in record.items() if k != "ts"}
        if key in seen:
            if seen[key] != attempt:
                raise ValueError("conflicting attempt ID")
            continue
        if not fields <= attempt.keys() or attempt["failure_scope"] not in _SCOPES:
            raise ValueError("incomplete attempt or unknown failure scope")
        hypothesis = _identifier(attempt["hypothesis_id"])
        _identifier(attempt["branch_id"])
        _identifier(attempt["evidence_ref"])
        seen[key] = attempt
        group = groups.setdefault(hypothesis, {}).setdefault(
            attempt["failure_scope"], {"budget_spent": 0, "attempts": []})
        group["attempts"].append(attempt)
        group["budget_spent"] += _cost(attempt["budget_spent"])
        total += attempt["budget_spent"]
    return {"budget_spent": _cost(total), "by_hypothesis": groups}


def classify_host_noise(observed_sd: float | None = None, threshold: float | None = None,
                        diagnostics=(), *,
                        pairs: int = 2) -> str:
    """Compare paired SD and fresh signed A/A differences in identical units.

    Pass an empty or partial sequence while awaiting the planned diagnostics.
    The runner derives a positive threshold from its calibration policy.
    """
    if (not _number(observed_sd) or observed_sd < 0 or not _number(threshold)
            or threshold <= 0 or type(pairs) is not int or pairs < 1
            or not isinstance(diagnostics, (tuple, list)) or len(diagnostics) > pairs
            or not all(_number(d) for d in diagnostics)):
        return "INVALID_INPUT"
    if observed_sd < threshold:
        return "OK"
    if len(diagnostics) < pairs:
        return "TRIGGERED"
    if all(abs(d) >= threshold for d in diagnostics):
        return "HOST_NOISY"
    return "OK"


def _digest(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", value):
        raise ValueError("expected a 64-digit hexadecimal SHA-256")
    return value.lower()


def sha256_file(path: str | Path, expected: str | None = None) -> str:
    """Stream one artifact. Raise ValueError on mismatch, OSError on IO failure."""
    if expected is not None:
        expected = _digest(expected)
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    actual = digest.hexdigest()
    if expected is not None and actual != expected:
        raise ValueError("SHA-256 mismatch")
    return actual


def group_identical_builds(runs: list[dict]) -> dict:
    """Group all runs by content, without inferring independent layouts."""
    groups = defaultdict(list)
    total = 0
    for run in runs:
        groups[_digest(run.get("sha256"))].append(run.copy())
        total += _cost(run.get("cost"))
    return {"by_sha256": dict(groups), "total_cost": _cost(total)}


def check_event_coverage(precondition: int, trigger: int, outcome: int,
                         floor: int, *, candidate_ok: bool) -> str:
    """Check one seed and event. Counts are nested linked model sequences."""
    if (any(type(n) is not int for n in (precondition, trigger, outcome, floor))
            or floor < 1 or not precondition >= trigger >= outcome >= 0
            or type(candidate_ok) is not bool):
        return "INFRA"
    if not candidate_ok:
        return "FAIL"
    return "PASS" if outcome >= floor else "INFRA"


def classify_mutation(baseline_ok: bool, detected: bool, *, build_ok: bool = True,
                      timeout: bool = False, framework_error: bool = False) -> str:
    """Count only intended fault detection after a passing unmodified control."""
    if (baseline_ok is not True or build_ok is not True or timeout is not False
            or framework_error is not False or type(detected) is not bool):
        return "INFRA"
    return "KILLED" if detected else "SURVIVED"
