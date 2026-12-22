"""Synthetic tests. No account, mailbox, credentials or network needed."""
from copy import deepcopy
import csv
from io import StringIO
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "account-cleanup" / "scripts"))
sys.path.insert(0, str(ROOT / "tools"))
import domains
import ledger
import build

NOW = ledger.stamp("2026-03-20T14:00:00Z")


class Cleanup(unittest.TestCase):
    def setUp(self):
        self.data = ledger.validate(ledger.read(ROOT / "examples" / "demo.json"))
        self.rows = {r["id"]: r for r in self.data["profiles"]}

    def choose(self, changes):
        return {"version": 1, "source": ledger.fingerprint(self.data), "choices": changes}

    def test_scoped_plan(self):
        new = ledger.apply(self.data, self.choose({k: "delete" for k in ("P001","P002","P003","P005")}))
        plan = ledger.plan(new, NOW)
        self.assertEqual(["P001"], plan["review_for_closure"])
        self.assertEqual(["P008"], plan["review_for_reminder"])
        self.assertEqual(["P009"], plan["needs_user"])
        self.assertEqual({"P002", "P003", "P005", "P007", "P010"}, set(plan["hold"]))
        self.assertEqual("keep", self.rows["P004"]["choice"])

    def test_next_steps_round_trip_without_changing_decisions_or_status(self):
        edits = self.choose({})
        edits["followups"] = {
            "P001": {"option": self.rows["P001"]["options"][0], "note": "Check the shared library first."},
            "P002": {"option": "", "note": "I will look in my archive."},
            "P008": {"option": self.rows["P008"]["options"][2], "note": ""},
        }
        saved = ledger.apply(self.data, edits)
        self.assertEqual(ledger.summary(saved), ledger.summary(self.data))
        self.assertNotIn("followup", self.rows["P001"])
        self.assertFalse(ledger.plan(saved, NOW)["review_for_reminder"])
        html = ledger.review(ledger.validate(json.loads(json.dumps(saved))))
        view = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', html)[1])
        cards = {r["id"]: r for r in view["rows"]}
        for key, value in edits["followups"].items():
            self.assertEqual(value, cards[key]["followup"])
        self.assertNotEqual(cards["P001"]["options"], cards["P002"]["options"])
        for key in ("P004", "P006"):
            self.assertNotIn("options", cards[key])
        changes = {"version":1, "source":ledger.fingerprint(saved), "choices":{"P001":"delete","P002":"keep"},
                   "followups":{"P008":None}}
        after = ledger.apply(saved, changes)
        self.assertIn("followup", after["profiles"][0])
        self.assertIn("P001", ledger.plan(after, NOW)["hold"])
        self.assertNotIn("followup", after["profiles"][1])
        self.assertNotIn("options", after["profiles"][1])
        self.assertNotIn("followup", after["profiles"][-1])

    def outcome(self, item, state="removed", ref="Verified1", at="2026-03-19T13:00:00Z"):
        return {"id": item, "mailbox": self.rows[item]["mailbox"], "state": state,
                "at": at, "ref": ref, "note": "The provider confirmed this outcome."}

    def resolve(self, data, *results):
        return ledger.resolve(data, {"version":1, "source":ledger.fingerprint(data), "outcomes":list(results)})

    def test_owner_step_is_prepared_and_retires_on_closure(self):
        self.assertEqual(["P009"], ledger.summary(self.data)["needs_user"])
        self.assertEqual(1, ledger.summary(self.data)["partly_done_services"])
        item = self.rows["P009"]
        item.update(checked="2026-03-20T14:00:00Z", due="2026-03-25T10:00:00Z")
        change = self.choose({})
        change["followups"] = {"P009":{"option":"","note":"Use the existing support thread."}}
        original = ledger.apply(self.data, change)
        done = self.resolve(original, self.outcome("P009"))
        row = next(r for r in done["profiles"] if r["id"] == "P009")
        self.assertFalse({"due","checked","handoff","options","followup","hold"} & row.keys())
        self.assertEqual(2, ledger.summary(done)["by_state"]["removed"])
        self.assertEqual(0, ledger.summary(done)["partly_done_services"])
        self.assertEqual([], ledger.plan(done, NOW)["needs_user"])
        self.assertNotIn(item["next"], ledger.review(done))
        self.assertIn(item["next"], ledger.review(self.data))
        self.assertIn(item["next"], next(r for r in original["profiles"] if r["id"] == "P009")["next"])
        self.assertIn("Use the existing support thread.", ledger.review(original))
        self.assertNotIn(item["next"], ledger.review(original))
        self.assertRaises(ValueError, self.resolve, done, self.outcome("P009"))

    def test_correction_is_attributed_to_original_date_and_right_profile(self):
        self.rows["P006"]["org"] = "Second"
        row = self.rows["P008"]
        row["events"].append({"kind":"reminder","at":"2026-03-16T09:00:00Z","ref":"Sent"})
        first = self.outcome("P008", at="2026-03-11T09:00:00Z")
        done = self.resolve(self.data, first)
        self.assertEqual(["request","outcome","reminder"], [e["kind"] for e in done["profiles"][-1]["events"]])
        self.assertEqual(1,ledger.summary(done)["reminders"]["answered"])
        self.assertEqual(1,ledger.summary(done)["reminders"]["no_recorded_response"])
        row["events"].insert(1, {"kind":"reply","at":first["at"],"ref":first["ref"]})
        done = self.resolve(self.data, first)
        self.assertEqual(3,len(done["profiles"][-1]["events"]))
        self.assertEqual("needs_user",self.rows["P009"]["state"])
        self.assertEqual("needs_user",next(r for r in done["profiles"] if r["id"]=="P009")["state"])
        self.assertRaises(ValueError, self.resolve, self.data, dict(first, at="2026-03-11T10:00:00Z"))

    def test_resolve_is_atomic_and_rejects_uncertain_or_mismatched_updates(self):
        first = self.outcome("P009")
        second = self.outcome("P007", ref="Verified2")
        before = deepcopy(self.data)
        for bad in (dict(second, mailbox="M2"), dict(second, id="P404"), dict(second, note=""),
                    dict(second, ref="E5"), self.outcome("P004"), self.outcome("P006"), first,
                    *(dict(second, state=state) for state in ledger.STATES if state not in ledger.FINAL)):
            self.assertRaises(ValueError, self.resolve, self.data, first, bad)
            self.assertEqual(before, self.data)
        with self.assertRaises(ValueError):
            ledger.resolve(self.data, {"version":1,"source":"stale","outcomes":[first]})
        done = self.resolve(self.data, dict(first,state="not_found"), dict(second,state="erased"))
        self.assertEqual(1,ledger.summary(done)["by_state"]["removed"])
        self.assertEqual(1,ledger.summary(done)["by_state"]["not_found"])
        self.assertEqual(1,ledger.summary(done)["by_state"]["erased"])

    def test_keep_hides_handoff_and_rejects_contacts_or_private_links(self):
        item = self.rows["P009"]
        protected = ledger.apply(self.data,self.choose({"P009":"keep"}))
        self.assertNotIn(item["handoff"]["prepared"],ledger.review(protected))
        self.assertFalse(ledger.summary(protected)["needs_user"])
        self.assertFalse(ledger.summary(protected)["partly_done_services"])
        for field in ("prepared","resume"):
            for value in ("https://example.org/sign-in","name@example.org","secret=xyz",""):
                register = deepcopy(self.data)
                next(r for r in register["profiles"] if r["id"]=="P009")["handoff"][field] = value
                self.assertRaises(ValueError,ledger.validate,register)
        self.rows["P006"]["handoff"]=item["handoff"]
        self.assertRaises(ValueError,ledger.validate,self.data)

    def test_mobile_preview_without_scripts_is_safe_and_filterable(self):
        self.rows["P001"]["label"] = "<img onerror=alert(1)> __OFFLINE_DATA__"
        html = ledger.review(ledger.validate(self.data))
        plain = html.split('<div id="preview">',1)[1].split('<div id="interactive"',1)[0]
        self.assertNotIn("<img",plain)
        self.assertNotIn("<script",plain)
        self.assertEqual(len(self.data["profiles"]),plain.count("<article "))
        self.assertEqual(1,len(re.findall(r'<article class="[^"]*help',plain)))
        self.assertEqual(2,len(re.findall(r'<article class="[^"]*mixed',plain)))
        self.assertLess(plain.index("Beacon Forum"),plain.index("Northwind Books"))
        self.assertIn(self.rows["P009"]["handoff"]["resume"],plain)
        self.assertIn(self.rows["P009"]["next"],plain)
        self.assertNotIn('"events"',plain)
        for mode in ("help","waiting","mixed","closed"):
            self.assertIn(f'id="show-{mode}"',plain)
            self.assertIn(f'#show-{mode}:checked~.cards article:not(.{mode})',html)
        view=json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>',html)[1])
        self.assertEqual(["P006","P009"],[r["id"] for r in view["rows"] if r["mixed"]])

    def test_reject_stale_unknown_or_unsafe_next_steps_atomically(self):
        original = deepcopy(self.data)
        note = {"option":"", "note":"Leave this to me."}
        for key, value in [("P404",note), ("P004",note), ("P006",note), ("P003",note),
                           ("P001",{"option":"Not an offered action","note":""}),
                           ("P001",{"option":self.rows["P002"]["options"][0],"note":""}),
                           ("P001",{"option":"","note":"   "}), ("P001",{"option":"","note":"a"*501}),
                           ("P001",{"option":"","note":"person@example.org"}),
                           ("P001",{"option":"","note":"token=abc"}), ("P001",{"approve":True})]:
            changes = self.choose({"P003":"keep","P002":"delete"})
            changes["followups"] = {"P007":note,key:value}
            with self.assertRaises(ValueError):
                ledger.apply(self.data, changes)
            self.assertEqual(original, self.data)
        stale = self.choose({})
        stale["followups"] = {"P001":note}
        self.rows["P001"]["options"].reverse()
        with self.assertRaises(ValueError):
            ledger.apply(self.data, stale)

    def test_choices_are_bound_to_case_and_render_as_text(self):
        changes = self.choose({})
        hostile = "</script><img src=x onerror=alert(1)>"
        changes["followups"] = {"P008":{"option":"","note":hostile}}
        saved = ledger.apply(self.data, changes)
        self.assertNotIn(hostile, ledger.review(saved))
        saved["profiles"][0]["next"] = "Unrelated change"
        ledger.validate(saved)
        saved["profiles"][-1]["state"] = "received"
        with self.assertRaises(ValueError):
            ledger.validate(saved)

    def test_legacy_options_and_context(self):
        row = self.rows["P008"]
        row.pop("options")
        original = ledger.options(self.data, row)
        self.assertTrue(any("2026-03-18" in s for s in original))
        row["events"].append({"kind":"reminder","at":"2026-03-19T10:00:00Z","ref":"Later"})
        self.assertNotEqual(original, ledger.options(self.data, row))
        for state in ledger.STATES:
            row["state"] = state
            opts = ledger.options(self.data, row)
            self.assertEqual(bool(opts), state not in ledger.FINAL)
            if opts:
                self.assertTrue(2 <= len(set(opts)) == len(opts) <= 4)
        row["state"] = "cooling_off"
        self.assertFalse(any("reminder" in x for x in ledger.options(self.data, row)))
        for bad in [None, "word", [], ["One"], ["Duplicate","duplicate"],
                    ["One","Two","Three","Four","Five"], ["a"*221,"ok"], ["a","https://example.org"]]:
            row["options"] = bad
            with self.assertRaises(ValueError):
                ledger.validate(self.data)

    def brand_account(self):
        row = self.rows["P001"]
        row.update(choice="delete", service="Pine", org="Retail", access="Stores", brand_check={
            "scope": "single_personal", "complete": True, "through": self.data["coverage"][0]["through"],
            "others": [
                {"name":"Reed", "state":"clear", "evidence":"Past order delivered. No open returns."},
                {"name":"Vale", "state":"clear", "evidence":"No active plans or balance in the account."},
            ]})
        row.pop("options")
        ledger.validate(self.data)
        return row

    def test_brand_changes_stop_only_the_affected_profile(self):
        row = self.brand_account()
        scope = ledger.brand_key(row)
        row["brand_check"]["others"].reverse()
        self.assertEqual(scope, ledger.brand_key(row))
        self.assertIn("P001", ledger.plan(self.data, NOW, brand_scope=["P001"])["hold"])
        before = ledger.plan(self.data, NOW, brand_scope=[scope])
        self.assertIn("P001", before["review_for_closure"])
        row["brand_check"]["others"].append({"name": "New Brand", "state": "clear", "evidence": "Closed order."})
        current = ledger.plan(ledger.validate(self.data), NOW, brand_scope=[scope])
        self.assertIn("P001", current["hold"])
        self.assertEqual(set(before["review_for_closure"]) - {"P001"}, set(current["review_for_closure"]))
        self.assertIn("P001", ledger.queue(self.data, NOW, brand_scope=[scope])["lanes"]["on_hold"])
        row["brand_check"]["others"].pop()
        row["label"] = "Another profile"
        self.assertIn("P001", ledger.plan(self.data, NOW, brand_scope=[scope])["hold"])
        with self.assertRaises(ValueError):
            ledger.plan(self.data, NOW, brand_scope=[scope, ledger.brand_key(row)])

    @unittest.skipUnless(os.name == "posix", "POSIX file modes")
    def test_private_export_is_owner_only_even_with_permissive_umask(self):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / "choices.json"
            old = os.umask(0)
            try:
                ledger.write(f, "{}")
            finally:
                os.umask(old)
            self.assertEqual(f.stat().st_mode & 0o777, 0o600)
            link = f.with_name("link")
            link.symlink_to(f)
            with self.assertRaises(FileExistsError):
                ledger.write(link, "changed")
            self.assertEqual(f.read_text(), "{}")

    def test_single_registration_delegation_is_scoped_and_not_saved(self):
        row = self.brand_account()
        before = deepcopy(self.data)
        self.assertIn("P001", ledger.plan(self.data, NOW)["hold"])
        plans = ledger.plan(self.data, NOW, brand_scope=[ledger.brand_key(self.rows["P001"])])
        self.assertEqual(["P001"], plans["review_for_closure"])
        self.assertEqual(self.data, before)
        self.assertIn("P001", ledger.plan(self.data, NOW)["hold"])
        with self.assertRaises(ValueError):
            ledger.plan(self.data, NOW, brand_scope=["P005"])
        page = ledger.review(self.data)
        self.assertIn("Past order delivered", page)
        self.assertIn("No active plans or balance", page)
        self.assertEqual(10, ledger.summary(self.data)["profiles"])
        row["events"].append({"kind":"request","at":"2026-03-20T12:00:00Z","ref":"SentPine"})
        self.assertNotIn("P001", ledger.plan(self.data, NOW, brand_scope=[ledger.brand_key(self.rows["P001"])])["review_for_closure"])

    def test_each_brand_must_be_clear_and_evidence_current(self):
        row = self.brand_account()
        for state in ("keep", "active", "unknown"):
            for other in row["brand_check"]["others"]:
                other["state"] = state
                self.assertIn("P001", ledger.plan(ledger.validate(self.data), NOW, brand_scope=[ledger.brand_key(self.rows["P001"])])["hold"])
                other["state"] = "clear"
        for field, value in (("complete", False), ("scope", "separate"), ("scope", "unknown"),
                             ("through", "2026-03-20T13:59:00Z"), ("through", "2026-03-20T14:01:00Z")):
            check = row["brand_check"]
            original, check[field] = check[field], value
            self.assertIn("P001", ledger.plan(ledger.validate(self.data), NOW, brand_scope=[ledger.brand_key(self.rows["P001"])])["hold"])
            check[field] = original
        self.data["coverage"][0]["status"] = "partial"
        self.assertIn("P001", ledger.plan(self.data, NOW, brand_scope=[ledger.brand_key(self.rows["P001"])])["hold"])

    def test_kept_brand_app_and_shared_access_both_block_closure(self):
        row = self.brand_account()
        self.rows["P004"].update(service="  rEeD  ", label="Mobile app")
        self.assertIn("P001", ledger.plan(self.data, NOW, brand_scope=[ledger.brand_key(self.rows["P001"])])["hold"])
        self.rows["P004"].update(service="Another name", access="stores")
        self.assertIn("P001", ledger.plan(self.data, NOW, brand_scope=[ledger.brand_key(self.rows["P001"])])["hold"])
        self.rows["P004"]["access"] = "Family"
        changed = ledger.apply(self.data, self.choose({"P001": "keep"}))
        self.assertNotIn("P001", ledger.plan(changed, NOW, brand_scope=[ledger.brand_key(self.rows["P001"])])["review_for_closure"])
        row.update(hold="Customer asked to wait")
        self.assertIn("P001", ledger.plan(self.data, NOW, brand_scope=[ledger.brand_key(self.rows["P001"])])["hold"])

    def test_brand_check_rejects_bad_evidence_and_file_permissions(self):
        check = self.brand_account()["brand_check"]
        original = deepcopy(check)
        for bad in ({"others":[]}, {"others":check["others"]*2}, {"complete":1}, {"consent":True},
                    {"others":[dict(check["others"][0], name="PINE")]},
                    {"others":[dict(check["others"][0], evidence="")]},
                    {"others":[dict(check["others"][0], state="probably")]}):
            check.update(bad)
            with self.assertRaises(ValueError):
                ledger.validate(self.data)
            check.clear()
            check.update(original)
        with self.assertRaises(ValueError):
            ledger.apply(self.data, dict(self.choose({}), brand_scope=[ledger.brand_key(self.rows["P001"])]))

    def test_independent_brands_same_inbox_keep_separate_choices(self):
        row = self.brand_account()
        row["brand_check"]["scope"] = "separate"
        self.assertIn("P001", ledger.plan(self.data, NOW, brand_scope=[ledger.brand_key(self.rows["P001"])])["hold"])
        row.pop("brand_check")
        row.pop("access")
        row.update(label="Pine login",evidence="Provider confirms independent accounts and access.")
        self.rows["P002"].update(service="Reed",org="Retail",mailbox="M1",label="Reed login",choice="keep")
        plan = ledger.plan(ledger.validate(self.data), NOW)
        self.assertEqual(["P001"], plan["review_for_closure"])
        self.assertEqual("keep", self.rows["P002"]["choice"])

    def test_partial_brand_reply_cannot_close_a_whole_account(self):
        self.brand_account()
        evidence = {"id":"P001","mailbox":"M1","state":"removed","ref":"ReplyPine",
                    "at":"2026-03-20T13:45:00Z","note":"Only the loyalty program is gone."}
        update = {"version":1,"source":ledger.fingerprint(self.data),"outcomes":[evidence]}
        with self.assertRaises(ValueError):
            ledger.resolve(self.data, update)
        evidence.update(whole_account=True, note="The provider confirms the entire account is gone.")
        final = ledger.resolve(self.data, update)
        self.assertEqual(ledger.summary(self.data)["by_state"]["removed"]+1,
                         ledger.summary(final)["by_state"]["removed"])
        self.assertNotIn("P001", ledger.plan(final, NOW, brand_scope=[ledger.brand_key(self.rows["P001"])])["review_for_closure"])

    def test_shared_login_stops_even_without_note(self):
        row = self.rows["P005"]
        row.pop("hold")
        row["choice"] = "delete"
        self.assertIn("P005", ledger.plan(self.data, NOW)["hold"])

    def test_alias_collision(self):
        self.rows["P002"].update(mailbox="M1", choice="delete")
        self.assertIn("P002", ledger.plan(self.data, NOW)["hold"])

    def test_keep_terminal_unknown_and_stale(self):
        snap = deepcopy(self.data)
        for key in ["P004","P006","P999"]:
            with self.assertRaises(ValueError):
                ledger.apply(self.data, self.choose({"P001":"delete",key:"delete"}))
            self.assertEqual(snap, self.data)
        stale = self.choose({"P001":"delete"})
        self.rows["P001"]["next"] = "Identity changed"
        with self.assertRaises(ValueError):
            ledger.apply(self.data, stale)

    def test_reminder_requires_fresh_reconciliation(self):
        item = self.rows["P008"]
        for field in ("due","checked"):
            value = item.pop(field)
            self.assertFalse(ledger.plan(self.data, NOW)["review_for_reminder"])
            item[field] = value
        item["checked"] = "2026-03-12T08:00:00Z"
        self.assertFalse(ledger.plan(self.data, NOW)["review_for_reminder"])
        item["checked"] = "2026-03-20T14:00:00Z"
        item["events"].append({"kind":"note","at":"2026-03-20T14:01:00Z","ref":"Future"})
        self.assertFalse(ledger.plan(self.data, NOW)["review_for_reminder"])

    def test_previous_activity_suppresses_reminder(self):
        item = self.rows["P008"]
        for kind in ("bounce","reply","reminder","receipt","uncertain","outcome"):
            item["events"].append({"at":"2026-03-11T00:00:00Z","ref":"Other","kind":kind})
            self.assertFalse(ledger.plan(ledger.validate(self.data), NOW)["review_for_reminder"])
            item["events"].pop()

    def test_count_organizations_once_and_match_after_send(self):
        row = self.rows["P008"]
        self.rows["P006"]["org"] = row["org"] = "SameCompany"
        row["events"].extend([{"kind":"reply","ref":"Before","at":"2026-03-11T00:00:00Z"},
                              {"kind":"reminder","ref":"Sent","at":"2026-03-12T00:00:00Z"}])
        summary = ledger.summary(ledger.validate(self.data))["reminders"]
        self.assertEqual((2,1,1),(summary["messages"],summary["organizations"],summary["answered"]))
        row["org"] = "OtherCompany"
        self.assertEqual(1,ledger.summary(self.data)["reminders"]["no_recorded_response"])
        row["events"].append({"kind":"receipt","ref":"Ack","at":"2026-03-13T00:00:00Z"})
        self.assertEqual(1,ledger.summary(self.data)["reminders"]["receipt_only"])

    def test_secret_keys_raw_addresses_and_malformed_records(self):
        for bad in ({"password":"x"},{"mailbox":"Nobody"},{"label":"name@example.org"},
                    {"next":"https://example.org/private"},{"state":"removed"},{"state":"waiting"}):
            d = deepcopy(self.data)
            d["profiles"][0].update(bad)
            with self.assertRaises(ValueError):
                ledger.validate(d)
        with self.assertRaises(ValueError):
            ledger.object_pairs([("id","one"),("id","two")])

    def test_no_overwrites_or_duplicate_evidence(self):
        with tempfile.TemporaryDirectory() as path:
            f = Path(path) / "private.json"
            ledger.write(f, "first")
            with self.assertRaises(FileExistsError):
                ledger.write(f, "second")
            self.assertEqual("first", f.read_text())
        self.rows["P007"]["events"][0]["ref"]="E1"
        with self.assertRaises(ValueError):
            ledger.validate(self.data)

    def test_safe_render(self):
        hostile = "</script><img src=x onerror=alert(1)>"
        self.rows["P001"]["service"] = hostile
        html = ledger.review(ledger.validate(self.data))
        self.assertNotIn(hostile, html)
        self.assertNotIn("innerHTML", html)
        view = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', html)[1])
        self.assertEqual(hostile, view["rows"][0]["service"])
        self.assertNotIn("events",view["rows"][0])
        self.assertNotIn("E1",view["rows"][5])

    def test_large_review(self):
        self.data["profiles"] = [dict(self.rows["P001"], id=f"P{n}", service=f"Service {n}",
                                      org=f"Org{n}", choice="delete") for n in range(500)]
        self.assertEqual(500,len(ledger.plan(ledger.validate(self.data), NOW)["review_for_closure"]))
        self.assertIn("Service 499", ledger.review(self.data))

    def test_csv_hosts_only(self):
        s = StringIO()
        out = csv.writer(s)
        out.writerow(["name","url","username","password","note"])
        for url in ["https://user:other@BOOKS.example:443/a?secret=q","http://books.example/",
                    "http://127.0.0.1","http://[::1]","https://my.domain.internal","android://x",
                    "https://[","file:///tmp/x","https://shop.example/#oops","http://printer.local"]:
            out.writerow(["Title",url,"nobody","fiction","notes"])
        s.seek(0)
        self.assertEqual(["books.example","shop.example"],domains.extract(s))
        with self.assertRaises(ValueError):
            domains.extract(StringIO("url,url\nx,y\n"))

    def test_zip_and_plain_guide_match_sources(self):
        with zipfile.ZipFile(ROOT / "dist" / "account-cleanup.zip") as z:
            self.assertIsNone(z.testzip())
            self.assertEqual({"account-cleanup/"+x for x in build.FILES+["LICENSE"]},set(z.namelist()))
            for name in build.FILES:
                self.assertEqual(build.package_source(name).read_bytes(),z.read("account-cleanup/"+name))
        self.assertEqual(build.portable(),(ROOT / "dist" / "account-cleanup.md").read_bytes())
        self.assertEqual((ROOT/"examples"/"review.html").read_bytes(),ledger.review(self.data, demo=True).encode())


if __name__ == "__main__":
    unittest.main()
