#!/usr/bin/env python3
"""Offline review and reconciliation for a private account inventory. No network I/O."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys

STATES = {
    "found": "Found", "waiting": "Waiting for a reply", "received": "Receipt only",
    "processing": "In progress", "needs_user": "Your help needed", "cooling_off": "Waiting period",
    "paused": "On hold", "uncertain": "Submission uncertain", "bounced": "Delivery failed",
    "refused": "Declined", "partial": "Partly completed", "reported": "Reported by you",
    "removed": "Removal confirmed", "not_found": "No account found", "erased": "Records erased",
}
FINAL = {"removed", "not_found", "erased"}
CHOICES = {"keep", "review", "delete"}
EVENTS = {"request", "reminder", "receipt", "reply", "bounce", "outcome", "note", "uncertain"}
ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,39}\Z")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def object_pairs(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON key")
    return obj


def read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=object_pairs)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON at line {exc.lineno}") from None


def write(path, content):
    # Exclusive creation protects the current checkpoint, including through symlinks.
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as out:
        out.write(content)


def stamp(value):
    require(isinstance(value, str) and "T" in value, "Use a timestamp including timezone")
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("Invalid date or time") from None
    require(dt.tzinfo is not None, "A time offset is required")
    return dt.astimezone(timezone.utc)


def text(value):
    require(isinstance(value, str) and value.strip() and len(value) <= 500, "Use short, non-empty text")
    require(not re.search(r"@|://|[\x00-\x08\x0b-\x1f]|\b(?:password|token|secret|otp)\s*[:=]", value, re.I),
            "Use mailbox labels and safe notes without links or secrets")


def keys(row, required, optional=()):
    require(isinstance(row, dict) and set(required) <= row.keys()
            and row.keys() <= set(required) | set(optional), "Unexpected or missing fields")


def token(value):
    require(isinstance(value, str) and ID.fullmatch(value), "Use short, stable identifiers")


def validate(data):
    keys(data, ["version", "coverage", "profiles"])
    require(type(data["version"]) is int and data["version"] == 1, "Unsupported version")
    require(isinstance(data["coverage"], list) and isinstance(data["profiles"], list), "Expected lists")
    boxes, ids, refs = set(), set(), set()
    for box in data["coverage"]:
        keys(box, ["mailbox", "through", "status", "scope"])
        token(box["mailbox"])
        require(box["mailbox"] not in boxes, "Repeated coverage label")
        boxes.add(box["mailbox"])
        require(box["status"] in ("complete", "partial", "unavailable"), "Unknown coverage")
        if box["status"] != "unavailable" or box["through"]:
            stamp(box["through"])
        text(box["scope"])
    for row in data["profiles"]:
        keys(row, ["id", "service", "mailbox", "confidence", "evidence", "choice", "state", "next", "events"],
             ["org", "access", "hold", "due", "checked", "label"])
        for name in ("id", "mailbox", "access", "org"):
            if name in row:
                token(row[name])
        require(row["id"] not in ids, "Repeated profile ID")
        ids.add(row["id"])
        require(row["mailbox"] in boxes, "Missing mailbox coverage")
        for field in ("service", "evidence", "next", "hold", "label"):
            if field in row:
                text(row[field])
        require(row["choice"] in CHOICES and row["state"] in STATES, "Unknown choice or state")
        require(row["confidence"] in ("confirmed", "likely", "weak"), "Unknown evidence level")
        for name in ("checked", "due"):
            if name in row:
                stamp(row[name])
        require(isinstance(row["events"], list), "Events must be a list")
        last = None
        for event in row["events"]:
            keys(event, ["kind", "at", "ref"], ["note"])
            kind = event["kind"]
            require(kind in EVENTS, "Unknown event type")
            if "note" in event:
                text(event["note"])
            token(event["ref"])
            key = (row["mailbox"], event["ref"])
            require(key not in refs, "Reused event reference in this mailbox")
            refs.add(key)
            at = stamp(event["at"])
            require(last is None or at >= last, "Sort events by time")
            last = at
        if row["state"] in FINAL:
            require(any(e["kind"] == "outcome" and e.get("note") for e in row["events"]),
                    "A final state needs a provider outcome with a note")
        if row["state"] == "waiting":
            require(any(e["kind"] == "request" for e in row["events"]), "A waiting case needs a request")
    return data


def fingerprint(data):
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode()).hexdigest()


def key_for(row):
    return row.get("org", row["service"]).casefold().strip()


def summary(data):
    rows = data["profiles"]
    sends, after, receipts, bounced = set(), set(), set(), set()
    messages = 0
    for row in rows:
        first = None
        org = key_for(row)
        for event in row["events"]:
            kind = event["kind"]
            if kind == "reminder":
                messages += 1
                sends.add(org)
                if first is None:
                    first = stamp(event["at"])
            elif first is not None and stamp(event["at"]) > first:
                if kind in {"reply", "outcome"}:
                    after.add(org)
                elif kind == "receipt":
                    receipts.add(org)
                elif kind == "bounce":
                    bounced.add(org)
    return {
        "profiles": len(rows),
        "services": len({r["service"].strip().casefold() for r in rows}),
        "organizations": len({key_for(r) for r in rows}),
        "by_state": dict(Counter(r["state"] for r in rows)),
        "by_choice": dict(Counter(r["choice"] for r in rows)),
        "reminders": {
            "messages": messages, "organizations": len(sends), "answered": len(after),
            "receipt_only": len(receipts - after), "delivery_issue_only": len(bounced - after - receipts),
            "no_recorded_response": len(sends - after - receipts - bounced),
        },
    }


def plan(data, now):
    """List candidates for manual preflight. This tool cannot authorize or execute actions."""
    result = {"review_for_closure": [], "review_for_reminder": [], "hold": {}}
    coverage = {c["mailbox"]: c for c in data["coverage"]}
    groups = defaultdict(list)
    for row in data["profiles"]:
        if row.get("access"):
            groups[row["access"]].append(row)
    for row in data["profiles"]:
        item = row["id"]
        if row["choice"] != "delete" or row["state"] in FINAL:
            continue
        kinds = [e["kind"] for e in row["events"] if e["kind"] != "note"]
        box = coverage[row["mailbox"]]
        if row.get("hold"):
            why = "Unresolved dependency"
        elif row["confidence"] != "confirmed":
            why = "Confirm ownership first"
        elif any(other["mailbox"] == row["mailbox"] and key_for(other) == key_for(row)
                 and other["id"] != item and other["state"] not in FINAL and
                 (not row.get("label") or not other.get("label") or row["label"] == other["label"])
                 for other in data["profiles"]):
            why = "Distinguish these registrations first"
        elif len(groups.get(row.get("access"), [])) > 1:
            why = "Resolve shared sign-in as a group"
        elif box["status"] != "complete":
            why = "Complete the mailbox check"
        elif row["state"] == "found" and not kinds:
            result["review_for_closure"].append(item)
            continue
        elif row["state"] != "waiting" or kinds != ["request"]:
            why = "Review the existing case"
        elif "due" not in row or not (next(stamp(e["at"]) for e in row["events"] if e["kind"] == "request") < stamp(row["due"]) <= now):
            why = "No due reminder"
        elif "checked" not in row or not (stamp(row["due"]) <= stamp(row["checked"]) <= now):
            why = "Reconcile all folders after the due date"
        elif not (stamp(row["events"][-1]["at"]) <= stamp(row["checked"]) <= stamp(box["through"]) <= now):
            why = "Refresh mailbox coverage and evidence"
        else:
            result["review_for_reminder"].append(item)
            continue
        result["hold"][item] = why
    return result


def apply(data, decisions):
    keys(decisions, ["version", "source", "choices"])
    require(type(decisions["version"]) is int and decisions["version"] == 1
            and decisions["source"] == fingerprint(data), "Stale choices. Generate a fresh review")
    changes = decisions["choices"]
    rows = {r["id"]: r for r in data["profiles"]}
    require(isinstance(changes, dict) and changes.keys() <= rows.keys(), "Unknown profile in choices")
    for item, value in changes.items():
        row = rows[item]
        require(value in CHOICES, "Unknown decision")
        require(row["state"] not in FINAL, "A completed profile is locked")
        require(row["choice"] != "keep" or value == "keep",
                "Existing Keep protection requires a direct user instruction")
    for item, value in changes.items():
        rows[item]["choice"] = value
    return validate(data)


def review(data):
    template = (Path(__file__).resolve().parents[1] / "assets" / "review.html").read_text(encoding="utf-8")
    fields = ("id", "service", "label", "mailbox", "confidence", "evidence", "state", "choice", "next", "hold")
    view = {"rows": [{key: r[key] for key in fields if key in r} for r in data["profiles"]],
            "source": fingerprint(data), "states": STATES, "closed": sorted(FINAL),
            "coverage": data["coverage"], "summary": summary(data)}
    packed = json.dumps(view, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
    require(template.count("__OFFLINE_DATA__") == 1, "Missing review template")
    return template.replace("__OFFLINE_DATA__", packed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("check", "plan", "review", "apply"):
        cmd = commands.add_parser(name)
        cmd.add_argument("register")
        if name == "apply":
            cmd.add_argument("choices")
        if name in ("apply", "review"):
            cmd.add_argument("output")
    args = parser.parse_args()
    data = validate(read(args.register))
    if args.action == "check":
        print(json.dumps(summary(data), indent=2))
    elif args.action == "plan":
        print(json.dumps(plan(data, datetime.now(timezone.utc)), indent=2))
    elif args.action == "review":
        write(args.output, review(data))
    else:
        write(args.output, json.dumps(apply(data, read(args.choices)), indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, RecursionError) as exc:
        detail = str(exc) if isinstance(exc, ValueError) and not isinstance(exc, UnicodeError) else "Check input, output name and permissions"
        print(f"Stopped. {detail}", file=sys.stderr)
        raise SystemExit(2)
