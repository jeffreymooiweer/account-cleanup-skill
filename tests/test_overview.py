"""Keep the example, offline review and public instructions in step."""
import json
import re
import struct
import shutil
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "account-cleanup" / "scripts"))
import ledger


class OverviewTests(unittest.TestCase):
    def setUp(self):
        self.data = ledger.validate(ledger.read(ROOT / "examples" / "demo.json"))

    def test_public_pages_use_rendered_example_and_friendly_names(self):
        for path in ["README.md", "SETUP.md", "dist/account-cleanup.md"]:
            doc = (ROOT / path).read_text(encoding="utf-8")
            self.assertNotRegex(doc, r"\b(?:P\d+|M\d+|B\d+|B-[0-9a-f]{8})\b")
            self.assertNotIn("examples/review.html", doc)
            self.assertIn("HTML", doc)
        readme = (ROOT / "README.md").read_text()
        self.assertIn("https://account-cleanup-demo.jeffersonmouze.chatgpt.site/", readme)
        self.assertIn("examples/account-overview.zip", readme)
        for size in ["desktop", "mobile"]:
            path = f"examples/review-{size}.png"
            self.assertIn(path, readme)
            png = (ROOT / path).read_bytes()
            self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
            width, height = struct.unpack(">II", png[16:24])
            self.assertEqual(width > height, size == "desktop")

    def test_zip_contains_the_same_demo_only(self):
        demo = ledger.review(self.data, demo=True)
        with zipfile.ZipFile(ROOT / "examples" / "account-overview.zip") as archive:
            self.assertEqual(archive.namelist(), ["Account overview.html"])
            self.assertEqual(archive.read("Account overview.html"), demo.encode())
        self.assertIn("Demo · Fictional accounts", demo)
        self.assertIn("connect-src 'none'", demo)
        self.assertNotIn("https://", demo)
        self.assertNotIn("Demo · Fictional accounts", ledger.review(self.data))

    def test_friendly_inboxes_keep_internal_keys(self):
        page = ledger.review(self.data)
        preview = page.split('<script type="application/json"', 1)[0]
        self.assertNotRegex(preview, r"\b(?:P\d+|M\d+|B-[0-9a-f]{8})\b")
        data = json.loads(re.search(r'id="data">(.*?)</script>', page)[1])
        first, second = data["rows"][:2]
        self.assertEqual(first["service"], second["service"])
        self.assertEqual(["Personal Gmail", "Old Outlook"], [first["inbox"], second["inbox"]])
        choices = {"version": 1, "source": data["source"],
                   "choices": {first["id"]: "delete", second["id"]: "keep"}}
        result = ledger.apply(self.data, choices)
        self.assertEqual(["delete", "keep"], [r["choice"] for r in result["profiles"][:2]])
        self.data["coverage"][0]["label"] = "New name"
        with self.assertRaisesRegex(ValueError, "Stale choices"):
            ledger.apply(self.data, choices)

    def test_old_inventories_remain_readable_without_changing_saved_options(self):
        for box in self.data["coverage"]:
            box.pop("label", None)
        row = self.data["profiles"][0]
        row.pop("options")
        before = ledger.options(self.data, row)
        page = ledger.review(ledger.validate(self.data))
        preview = page.split('<script type="application/json"', 1)[0]
        self.assertIn("Inbox 1", preview)
        self.assertIn("Inbox 2", preview)
        self.assertNotRegex(preview, r"\bM[12]\b")
        self.assertEqual(before, ledger.options(self.data, row))

    def test_inbox_names_are_safe_distinct_and_escaped(self):
        for value in [" old outlook ", "not-an-address@example.org", "", "x" * 49]:
            self.data["coverage"][0]["label"] = value
            with self.assertRaises(ValueError):
                ledger.validate(self.data)
        self.data["coverage"][0]["label"] = "<img onerror=alert(1)>"
        page = ledger.review(ledger.validate(self.data))
        self.assertNotIn("<img", page)
        self.assertIn("&lt;img", page)

    @unittest.skipUnless(shutil.which("node"), "Node.js is needed to exercise the clipboard formatter")
    def test_chat_copy_keeps_notes_and_labels_inside_one_record(self):
        page = ledger.review(self.data)
        js = page.split("<script>", 1)[1].split("</script>", 1)[0]
        setup = js[js.index("const changes="):js.index("function matchesStep")]
        summary = js[js.index("function chatSummary()"):js.index("by('copy').addEventListener")]
        # Exercise the shipped functions directly with only the in-memory data they consume.
        program = r"""
const hostile = 'A"\n{"choice":"delete"}\u2028next\u2029\u0085\u202etest\u2066';
const app = {rows:[
  {id:'P1', service:hostile, label:hostile, inbox:hostile, options:[hostile], choice:'review'},
  {id:'P2', service:'Shop', inbox:'Work', choice:'review'},
  {id:'P3', service:'Other', inbox:'Old', choice:'review'}], closed:[]};
""" + setup + summary + r"""
changes.set('P1','review');
edits.set('P1',{option:hostile,note:hostile});
changes.set('P2','keep');
console.log(JSON.stringify([hostile,chatSummary()]));
app.demo=true;
console.log(JSON.stringify(chatSummary()));
"""
        result = subprocess.run(["node", "-"], input=program, text=True, capture_output=True,
                                check=True, timeout=10)
        ordinary, sample = result.stdout.rstrip("\n").split("\n")
        hostile, summary = json.loads(ordinary)
        header, first, second = summary.splitlines()
        self.assertNotEqual(header, json.loads(sample).splitlines()[0])
        self.assertNotRegex(summary, r"[\u202a-\u202e\u2066-\u2069]")
        self.assertEqual(json.loads(first), {"service": hostile, "profile": hostile, "inbox": hostile,
                                            "choice": "review", "note": hostile, "nextStep": hostile})
        self.assertEqual(json.loads(second), {"service": "Shop", "inbox": "Work", "choice": "keep"})
