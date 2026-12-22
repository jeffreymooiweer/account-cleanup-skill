#!/usr/bin/env python3
"""Build distributable artifacts only from the public files named below."""
from hashlib import sha256
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "account-cleanup"
OUT = ROOT / "dist"
sys.path.insert(0, str(SKILL / "scripts"))
import ledger

GUIDES = ["run", "discovery", "register", "execution", "follow-up", "exposure"]
FILES = ["SKILL.md", "agents/openai.yaml", "assets/review.html", "scripts/ledger.py", "scripts/domains.py"]
FILES.extend(f"references/{name}.md" for name in GUIDES)


def source(path):
    if path.resolve() != path or not path.is_file():
        raise ValueError("A required file is missing or is a link")
    return path.read_bytes()


def package_source(name):
    # The source skill is provider-neutral. The ZIP also carries optional Codex UI metadata.
    if name == "agents/openai.yaml":
        return ROOT / "tools" / "openai.yaml"
    if name == "LICENSE":
        return ROOT / "LICENSE"
    return SKILL / name


def portable():
    entry = source(SKILL / "SKILL.md").decode().split("---\n", 2)[2]
    items = [entry.split("## Optional offline tools", 1)[0]]
    for name in GUIDES:
        content = source(SKILL / f"references/{name}.md").decode()
        if name == "register":
            # Keep internal examples and CLI syntax in the installable version only.
            content = content.split("## Optional offline helper", 1)[0]
            content = re.sub(r"```json\n.*?\n```\n", "", content, flags=re.S)
        items.append(content)
    body = "\n\n---\n\n".join(x.strip() for x in items)
    body = re.sub(r"\[([^\]]+)\]\((?:references/)?[a-z-]+\.md(?:#[a-z-]+)?\)", r"\1", body)
    intro = """# Account Cleanup · One-file guide

Use this document when the user asks for account cleanup. Start the read-only scan if the user already specified the inboxes. A bare link alone calls for one question about which inboxes to check. Follow the user's language and the host's permissions.

This edition includes all workflow instructions in one file. Give the user a private, interactive HTML overview as an attachment. Use a table with names and inboxes when files are unavailable. The user never needs to run code to get started. The optional helper scripts are available in the [skill package](https://github.com/jeffreymooiweer/account-cleanup-skill/raw/refs/heads/main/dist/account-cleanup.zip). Keep every personal inventory private.

"""
    return (intro + body + "\n").encode()


def build():
    OUT.mkdir(exist_ok=True)
    package = OUT / "account-cleanup.zip"
    guide = OUT / "account-cleanup.md"
    demo = ROOT / "examples" / "review.html"
    with zipfile.ZipFile(package, "w") as archive:
        for name in FILES + ["LICENSE"]:
            info = zipfile.ZipInfo("account-cleanup/" + name, (2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, source(package_source(name)))
    guide.write_bytes(portable())
    data = ledger.validate(ledger.read(ROOT / "examples" / "demo.json"))
    demo.write_bytes(ledger.review(data, demo=True).encode())
    with zipfile.ZipFile(demo.with_name("account-overview.zip"), "w") as archive:
        info = zipfile.ZipInfo("Account overview.html", (2026, 1, 1, 0, 0, 0))
        info.create_system = 3
        info.external_attr = 0o100644 << 16
        archive.writestr(info, source(demo), compress_type=zipfile.ZIP_DEFLATED)
    sums = "".join(f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in (guide, package))
    (OUT / "SHA256SUMS").write_bytes(sums.encode())
    print(sums, end="")


if __name__ == "__main__":
    build()
