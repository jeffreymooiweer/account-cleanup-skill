"""End-to-end offline exercises. All names, inboxes, events and dates are fictional."""
from copy import deepcopy
from pathlib import Path
import json
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "account-cleanup" / "scripts"))
import ledger


NOW = ledger.stamp("2026-03-20T14:00:00Z")


def event(kind, day, ref):
    return {"kind": kind, "ref": ref, "at": f"2026-03-{day:02d}T12:00:00Z"}


def step(data, stage, day, **extra):
    record = dict(id="P008", mailbox="M1", stage=stage, ref=f"Event{day}",
                  note="Verified case evidence.", at=f"2026-03-{day:02d}T13:00:00Z")
    record.update(extra)
    return ledger.advance(data, {"version": 1, "source": ledger.fingerprint(data), "steps": [record]})


class Workflow(unittest.TestCase):
    def setUp(self):
        self.data = ledger.validate(ledger.read(ROOT / "examples" / "demo.json"))
        self.rows = {r["id"]: r for r in self.data["profiles"]}

    def test_one_review_for_hundreds_does_not_decide_for_the_owner(self):
        for i in range(400):
            self.data["profiles"].append(dict(self.rows["P001"], id=f"A{i}", org=f"Shop{i}", service=f"Shop {i}"))
        original = deepcopy(self.data)
        q = ledger.queue(ledger.validate(self.data), NOW)
        ids = [item for lane in q["lanes"].values() for item in lane]
        self.assertEqual(len(ids), 410)
        self.assertEqual(len(set(ids)), 410)
        self.assertEqual(len(q["lanes"]["proposed"]), 401)
        self.assertFalse(q["lanes"]["review_for_closure"])
        self.assertEqual(original, self.data)
        changes = dict.fromkeys(q["lanes"]["proposed"], "delete")
        changes.update(A1="keep", A2="review")
        decision = {"version": 1, "source": ledger.fingerprint(self.data), "choices": changes}
        revised = ledger.apply(self.data, decision)
        lanes = ledger.queue(revised, NOW)["lanes"]
        self.assertIn("A1", lanes["protected"])
        self.assertIn("A2", lanes["undecided"])
        self.assertEqual(399, len(lanes["review_for_closure"]))
        self.data["profiles"].append(dict(self.rows["P001"], id="Later", org="Later", service="New find"))
        with self.assertRaises(ValueError):
            ledger.apply(self.data, decision)

    def test_proposal_is_explicit_filtered_and_bound_to_the_snapshot(self):
        for r in self.rows.values():
            r["proposal"] = "Example <tag> & lifetime."
        html = ledger.review(ledger.validate(self.data))
        preview = html.split('<div id="interactive"', 1)[0]
        self.assertIn('Proposed batch (1)', preview)
        self.assertIn('#show-proposed:checked~.cards article:not(.proposed)', preview)
        self.assertIn("Example &lt;tag&gt; &amp; lifetime.", preview)
        view = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', html)[1])
        self.assertEqual("B-" + ledger.fingerprint(self.data)[:8], view["batch"])
        self.assertEqual(["P001"], [r["id"] for r in view["rows"] if "proposal" in r])
        self.rows["P001"]["hold"] = "Open refund."
        self.assertFalse(ledger.proposed(self.data))
        self.rows["P001"].pop("hold")
        self.rows["P001"].pop("proposal")
        self.assertFalse(ledger.proposed(self.data))

    def test_no_batch_suggestion_with_a_collision_or_a_saved_preference(self):
        self.rows["P002"]["mailbox"] = "M1"
        self.assertFalse(ledger.proposed(self.data))
        self.rows["P002"]["mailbox"] = "M2"
        saved = ledger.apply(self.data, {"version": 1, "source": ledger.fingerprint(self.data),
                             "choices": {}, "followups": {"P001": {"option": "", "note": "Wait for me."}}})
        self.assertFalse(ledger.proposed(saved))

    def test_instructions_become_work_then_a_single_step_not_provider_processing(self):
        data = step(self.data, "receipt", 12)
        self.assertIn("P008", ledger.queue(data, NOW)["lanes"]["received"])
        data = step(data, "action_required", 13, next="Check the verified case portal.")
        q = ledger.queue(data, NOW)["lanes"]
        self.assertIn("P008", q["review_instructions"])
        self.assertNotIn("P008", q["needs_user"])
        self.assertFalse(q["review_for_reminder"])
        with self.assertRaises(ValueError):
            step(data, "receipt", 14)
        data = step(data, "portal_step", 14)
        self.assertIn("P008", ledger.queue(data, NOW)["lanes"]["awaiting_update"])
        self.assertEqual(1, sum(e["kind"] == "request" for e in data["profiles"][-1]["events"]))
        with self.assertRaises(ValueError):
            step(data, "portal_step", 15)
        data = step(data, "processing", 16)
        self.assertIn("P008", ledger.queue(data, NOW)["lanes"]["processing"])
        self.assertFalse(ledger.plan(data, NOW)["review_for_reminder"])

    def test_required_step_needs_a_prior_request_and_precise_instruction(self):
        with self.assertRaises(ValueError):
            step(self.data, "action_required", 12)
        with self.assertRaises(ValueError):
            step(self.data, "action_required", 12, next="Open the portal.", id="P009", mailbox="M2")
        with self.assertRaises(ValueError):
            step(self.data, "action_required", 12, next="See https://example.org/private")
        with self.assertRaises(ValueError):
            step(self.data, "processing", 12, next="Look up the form.")

    def test_support_hours_do_not_become_a_reminder_or_a_user_task(self):
        row = self.rows["P008"]
        row["revisit"] = "2026-03-23T09:00:00+01:00"
        before = ledger.queue(ledger.validate(self.data), NOW)
        self.assertEqual({"P008": row["revisit"]}, before["openings"])
        self.assertEqual(["P008"], before["lanes"]["support_closed"])
        due = ledger.stamp("2026-03-23T08:00:00Z")
        lanes = ledger.queue(self.data, due)["lanes"]
        self.assertEqual(["P008"], lanes["review_support_route"])
        self.assertFalse(lanes["review_for_reminder"])
        row["hold"] = "Stop work."
        self.assertIn("P008", ledger.queue(self.data, due)["lanes"]["on_hold"])
        row.pop("hold")
        data = step(self.data, "processing", 20)
        self.assertNotIn("revisit", data["profiles"][-1])
        self.assertIn("P008", ledger.queue(data, due)["lanes"]["processing"])

    def test_earlier_reply_and_rounds_are_distinct_even_at_one_organization(self):
        a, b = self.rows["P008"], self.rows["P007"]
        a["org"] = b["org"] = "TwoAddresses"
        a["events"] += [event("reply", 11, "Earlier"), event("reminder", 12, "One"),
                        event("step", 13, "Portal"), event("reminder", 16, "Two"),
                        event("reply", 17, "ReplyTwo")]
        b["events"].extend([event("reminder", 14, "Other"), event("receipt", 15, "OtherAuto")])
        results = ledger.summary(ledger.validate(self.data))["responses"]
        self.assertIn("P008", results["all_requests"]["profile_ids"]["answered"])
        self.assertIn("P008", results["reminder_1"]["profile_ids"]["no_recorded_response"])
        self.assertIn("P007", results["reminder_1"]["profile_ids"]["receipt_only"])
        self.assertEqual(1, results["reminder_1"]["by_organization"]["mixed"])
        self.assertEqual(["P008"], results["reminder_2"]["profile_ids"]["answered"])
        self.assertEqual(1, results["reminder_2"]["profiles"])
        self.assertFalse(ledger.queue(self.data, NOW)["lanes"]["review_for_reminder"])

    def test_cli_and_safety_states(self):
        raw = subprocess.check_output([sys.executable, "-B", ledger.__file__, "queue", ROOT / "examples/demo.json"])
        self.assertEqual(10, json.loads(raw)["profiles"])
        for state in ("uncertain", "cooling_off"):
            result = step(self.data, state, 18)
            self.assertIn("P008", ledger.queue(result, NOW)["lanes"]["check_mail_only"])
        for changes in ({"choice": "review"}, {"confidence": "weak"}, {"access": "Family"}):
            data = deepcopy(self.data)
            row = next(r for r in data["profiles"] if r["id"] == "P009")
            row.update(changes)
            self.assertFalse(ledger.queue(ledger.validate(data), NOW)["lanes"]["needs_user"])
            self.assertNotIn(row["handoff"]["prepared"], ledger.review(data))


if __name__ == "__main__":
    unittest.main()
