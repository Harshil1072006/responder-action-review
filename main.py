"""Responder Action Review."""

REQUIRED = {"triage": "open", "contain": "triage", "close": "contain"}
KINDS = {"open", "triage", "contain", "close", "handoff"}

def analyze(document):
    evidence_rows = records(document, "evidence")
    evidence = {token(row.get("id"), "id"): row for row in evidence_rows}
    identifiers(evidence_rows, "id")
    capture = {
        key: instant(row["captured_at"], "captured_at")
        for key, row in evidence.items() if "captured_at" in row
    }
    actions = records(document, "actions")
    identifiers(actions, "id")
    indexed = sorted((instant(row.get("at"), "at"), token(row.get("id"), "id"), row) for row in actions)
    accepted, cases, issues, trail = 0, {}, [], []
    for at, identity, row in indexed:
        case = token(row.get("incident"), "incident")
        kind = token(row.get("kind"), "kind")
        actor = token(row.get("owner"), "owner")
        if kind not in KINDS:
            raise ValueError(f"unknown action kind: {kind}")
        current = cases.get(case)
        before = current.copy() if current else None
        row_issues = []
        refs = row.get("evidence", [])
        if not isinstance(refs, list) or any(not isinstance(ref, str) for ref in refs):
            raise ValueError("evidence on actions must be a list of IDs")
        if kind != "open" and not refs:
            row_issues.append("evidence_missing")
        if set(refs) - evidence.keys():
            row_issues.append("evidence_unknown")
        known = sorted(set(refs) & evidence.keys())
        if any(ref in capture and capture[ref] > at for ref in known):
            row_issues.append("evidence_not_yet_captured")
        if any(evidence[ref].get("incident", case) != case for ref in known):
            row_issues.append("evidence_incident_mismatch")
        if "expected_state" in row and row["expected_state"] != (before or {}).get("state"):
            row_issues.append("stale_expected_state")
        if kind == "open":
            if current is not None:
                row_issues.append("already_opened")
        elif current is None or current["state"] == "close":
            row_issues.append("case_not_active")
        else:
            if actor != current["owner"]:
                row_issues.append("owner_mismatch")
            if kind in REQUIRED and REQUIRED[kind] != current["state"]:
                row_issues.append("invalid_transition")
        if kind == "handoff":
            next_owner, next_action = row.get("next_owner"), row.get("next_action")
            if not isinstance(next_owner, str) or not next_owner.strip() or next_owner.strip() == actor:
                row_issues.append("new_owner_missing_or_same")
            if not isinstance(next_action, str) or not next_action.strip():
                row_issues.append("next_action_missing")
        if row_issues:
            issues.append({"action": identity, "incident": case, "codes": row_issues})
        else:
            accepted += 1
            if kind == "handoff":
                current["owner"] = next_owner.strip()
            else:
                cases[case] = {"owner": actor, "state": kind}
        trail.append({
            "action": identity, "incident": case, "kind": kind,
            "at_utc": at.isoformat(), "actor": actor,
            "before": before, "after": (cases.get(case) or {}).copy() or None,
            "accepted": not row_issues, "evidence": sorted(set(refs)),
        })
    return {"accepted": accepted, "review_needed": len(issues), "cases": cases,
            "issues": issues, "trail": trail}


import argparse
import json
from pathlib import Path

def records(document, field):
    value = document.get(field)
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError(f"{field} must be a list of objects")
    return value

def token(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a nonempty string")
    return value.strip()

def identifiers(items, field):
    seen = set()
    for item in items:
        key = token(item.get(field), field)
        if key in seen:
            raise ValueError(f"duplicate {field}: {key}")
        seen.add(key)
    return seen

def instant(value, field):
    from datetime import datetime, timezone
    text = token(value, field)
    try:
        result = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO 8601 timestamp") from exc
    if result.tzinfo is None:
        raise ValueError(f"{field} must include a UTC offset")
    return result.astimezone(timezone.utc)

def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("input must be a JSON object")
        result = analyze(payload)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))

if __name__ == "__main__":
    main()
