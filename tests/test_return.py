"""Rehearse a return from the owner's browser with fictional profiles only."""
from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "account-cleanup" / "scripts"))
import ledger


def update(data, *steps):
    return {"version": 1, "source": ledger.fingerprint(data), "steps": list(steps)}


def step(stage, **changes):
    return dict({"id": "P009", "mailbox": "M2", "ref": "Proof9", "stage": stage,
                 "at": "2026-03-20T14:00:00Z", "note": "The page shows the current case."}, **changes)


def profile(data, key="P009"):
    return next(row for row in data["profiles"] if row["id"] == key)


NOW = ledger.stamp("2026-03-20T14:00:00Z")


class ReturnTests(unittest.TestCase):
    def setUp(self):
        self.data = ledger.validate(ledger.read(ROOT / "examples" / "demo.json"))

    def test_return_does_not_repeat_the_sign_in_or_change_a_sibling(self):
        original = deepcopy(self.data)
        change = update(self.data, step("submitted"))
        result = ledger.advance(self.data, change)
        self.assertEqual(self.data, original)
        self.assertEqual(profile(result, "P006"), profile(original, "P006"))
        self.assertEqual(profile(result)["state"], "waiting")
        self.assertFalse({"handoff", "options", "checked", "due"} & profile(result).keys())
        self.assertNotIn(profile(original)["handoff"]["prepared"], ledger.review(result))
        self.assertEqual([], ledger.plan(result, NOW)["needs_user"])
        self.assertRaises(ValueError, ledger.advance, result, change)
        self.assertRaises(ValueError, ledger.advance, result, update(result, step("submitted", ref="Again")))

    def test_email_only_before_and_after_the_deadline(self):
        due = "2026-04-04T16:30:00+02:00"
        result = ledger.advance(self.data, update(self.data, step("cooling_off", due=due)))
        self.assertIn("P009", ledger.plan(result, NOW)["hold"])
        for at in ("2026-04-04T14:30:00Z", "2027-01-01T10:00:00Z"):
            plan = ledger.plan(result, ledger.stamp(at))
            self.assertIn("P009", plan["check_mail_only"])
            for key in ("review_for_closure", "review_for_reminder", "needs_user"):
                self.assertNotIn("P009", plan[key])
        self.assertRaises(ValueError, ledger.advance, result, update(result, step("processing", ref="New")))
        self.assertEqual(1, ledger.summary(result)["by_state"]["removed"])
        final = dict(step("cooling_off"), state="removed", ref="Closed9",
                     note="The service confirmed account deletion.", at="2026-04-05T13:00:00Z")
        del final["stage"]
        done = ledger.resolve(result, {"version": 1, "source": ledger.fingerprint(result), "outcomes": [final]})
        self.assertNotIn("due", profile(done))
        self.assertNotIn("P009", ledger.plan(done, NOW)["check_mail_only"])
        self.assertEqual(2, ledger.summary(done)["by_state"]["removed"])

    def test_mobile_and_interactive_reviews_agree(self):
        change = step("cooling_off", due="2026-04-04T16:30:00+02:00")
        html = ledger.review(ledger.advance(self.data, update(self.data, change)))
        preview = html.split('<div id="interactive"', 1)[0]
        self.assertIn("Stay signed out (2)", preview)
        self.assertIn("04 Apr 2026 at 14:30 UTC", preview)
        view = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', html)[1])
        self.assertEqual({"P009", "P010"}, {r["id"] for r in view["rows"] if r["mail_only"]})
        self.assertIn(next(r for r in view["rows"] if r["id"] == "P009")["next"], preview)
        self.assertNotIn(profile(self.data)["next"], html)

    def test_redirect_or_unknown_date_never_creates_a_deadline(self):
        for stage in ("uncertain", "cooling_off"):
            changed = ledger.advance(self.data, update(self.data, step(stage)))
            self.assertNotIn("due", profile(changed))
            self.assertIn("P009", ledger.plan(changed, NOW)["check_mail_only"])
            self.assertNotIn("P009", ledger.plan(changed, NOW)["review_for_reminder"])
            self.assertEqual(1, ledger.summary(changed)["by_state"]["removed"])

    def test_distinguish_outgoing_portal_step_from_receipt_and_reply(self):
        row = profile(self.data, "P008")
        row["events"].append({"kind": "reminder", "at": "2026-03-19T13:00:00Z", "ref": "Follow8"})
        for stage, counts in [("portal_step", (0, 0)), ("receipt", (0, 1)), ("processing", (1, 0))]:
            change = update(self.data, step(stage, id="P008", mailbox=row["mailbox"]))
            data = ledger.advance(self.data, change)
            new = profile(data, "P008")
            self.assertEqual(1, sum(e["kind"] == "request" for e in new["events"]))
            self.assertFalse({"checked", "due"} & new.keys())
            before, after = [ledger.summary(d)["reminders"] for d in (self.data, data)]
            self.assertEqual(counts, tuple(after[k] - before[k] for k in ("answered", "receipt_only")))
            self.assertNotIn("P008", ledger.plan(data, NOW)["review_for_reminder"])

    def test_bad_batch_leaves_every_profile_unchanged(self):
        original = deepcopy(self.data)
        for bad in (step("receipt"), step("receipt", mailbox="M1"), step("receipt", id="Unknown"),
                    step("receipt", id="P004", mailbox="M1"), step("receipt", id="P006", mailbox="M1"),
                    step("receipt", id="P008", mailbox="M1", at="2025-01-01T00:00:00Z"),
                    step("receipt", id="P008", mailbox="M1", note="See https://example.org/case")):
            self.assertRaises(ValueError, ledger.advance, self.data, update(self.data, step("submitted"), bad))
        self.assertEqual(original, self.data)
        for bad in (step("removed"), step("portal_step"), step("submitted", due="2026-04-11T13:00:00Z"),
                    step("cooling_off", due="2026-03-19T13:00:00Z"), step("uncertain", at="2026-03-20"),
                    step("cooling_off", due="2026-04-14T13:00:00"), step("receipt", note="")):
            self.assertRaises(ValueError, ledger.advance, self.data, update(self.data, bad))

    def test_protections_and_saved_choices_survive(self):
        for fields in ({"choice": "keep"}, {"choice": "review"}, {"hold": "Refund pending."},
                       {"confidence": "weak"}, {"access": "Shared"}, {"state": "reported"},
                       {"state": "paused"}, {"state": "cooling_off"}):
            data = deepcopy(self.data)
            row = profile(data)
            row.pop("handoff")
            row.update(fields)
            self.assertRaises(ValueError, ledger.advance, ledger.validate(data), update(data, step("submitted")))
        saved = ledger.apply(self.data, {"version": 1, "source": ledger.fingerprint(self.data), "choices": {},
                                         "followups": {"P009": {"option": "", "note": "Wait for my reply."}}})
        self.assertIn("P009", ledger.plan(saved, NOW)["hold"])
        self.assertNotIn("P009", ledger.summary(saved)["needs_user"])
        self.assertNotIn(profile(self.data)["handoff"]["prepared"], ledger.review(saved))
        self.assertRaises(ValueError, ledger.advance, saved, update(saved, step("submitted")))

    def test_cli_writes_one_new_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            steps = path / "steps.json"
            out = path / "revised.json"
            steps.write_text(json.dumps(update(self.data, step("uncertain"))))
            command = [sys.executable, "-B", ledger.__file__, "advance", ROOT / "examples/demo.json", steps, out]
            subprocess.run(command, check=True, capture_output=True)
            saved = out.read_bytes()
            self.assertEqual("uncertain", profile(ledger.validate(ledger.read(out)))["state"])
            self.assertNotEqual(0, subprocess.run(command, capture_output=True).returncode)
            self.assertEqual(saved, out.read_bytes())
