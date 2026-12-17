"""Synthetic tests. No account, mailbox, credentials or network needed."""
from copy import deepcopy
import csv
from io import StringIO
import json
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
        self.assertEqual({"P002", "P003", "P005", "P007"}, set(plan["hold"]))
        self.assertEqual("keep", self.rows["P004"]["choice"])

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
                self.assertEqual((build.SKILL / name).read_bytes(),z.read("account-cleanup/"+name))
        self.assertEqual(build.portable(),(ROOT / "dist" / "account-cleanup.md").read_bytes())
        self.assertEqual((ROOT/"examples"/"review.html").read_bytes(),ledger.review(self.data).encode())


if __name__ == "__main__":
    unittest.main()
