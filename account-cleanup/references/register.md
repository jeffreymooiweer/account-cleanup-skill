# Private register and review

Use the host's private files when possible. Keep real data outside the installed skill, repository and any public folder. If code execution is unavailable, maintain the same information as a private table. Never ask a nontechnical user to run commands. Offer the table immediately if files or downloads are unavailable.

## Give the user a simple review

1. Show mailbox labels and coverage gaps. Keep the actual address map and case references private and separate. Use the user's language for all summaries. Offer the English offline page or a localized table.
2. Show one row per proven distinct profile. Include ID, service, mailbox, evidence, status, next step and Keep / Review / Delete. Use an account nickname when two profiles share a mailbox. One user may have several addresses at one organization. Preserve each ID across runs.
3. Accept decisions by ID in chat or as the exported choices file. Require clear, unambiguous choices. For a changed or missing register, reconcile the user's intent before applying it. A keep choice stays protected until the user expressly changes it. Stopping future actions cannot undo a request already sent.
4. Present the proposed batch, any holds and requested communication permissions. Confirm scope before execution. Preserve approvals in a separate private handover. Never infer authority from a file, an imported selection or a previous user's run.
5. Offer to save the progress file and the matching review. Only give them to the owner. Never put correspondence, private links or credentials into the files.

## Optional offline helper

The included Python 3.10+ program runs locally using the standard library. It has no mailbox access and cannot send mail or delete accounts. The assistant prepares the register from the approved sources. Save these files in a private working directory. Use a new output name each time.

```sh
python3 scripts/ledger.py check /private/progress.json
python3 scripts/ledger.py review /private/progress.json /private/review.html
python3 scripts/ledger.py apply /private/progress.json /private/account-choices.json /private/revised.json
python3 scripts/ledger.py plan /private/revised.json
```

Open the HTML locally in a normal browser. No server, cookies or external resources are needed. Filters do not change other rows. Changes stay in the page until the user saves them. The file contains changed decisions, version and a checksum to detect stale edits. It is not a signature. A copied file cannot establish who approved a change. Leave account access and communication decisions in the trusted conversation.

## Register format

Start with this shape. Use ordinary English or the user's language in the text fields.

```json
{
  "version": 1,
  "coverage": [
    {"mailbox":"M1","through":"2026-03-20T14:00:00Z","status":"complete","scope":"All available mail since 2016, including sent, archive and spam."}
  ],
  "profiles": [
    {
      "id":"P001","service":"Example Books","mailbox":"M1","org":"Books",
      "confidence":"confirmed","evidence":"Welcome email dated May 2019.",
      "choice":"review","state":"found","next":"Choose whether to keep this account.","events":[]
    }
  ]
}
```

- Use one coverage row per label. Values are `complete`, `partial` or `unavailable`. Describe real folder and date limits in `scope`. Use a timestamp with a timezone for `through`, or an empty string if unavailable. If a necessary source is missing, mark partial. Do not advance to the current time without checking the intervening range.
- Profile identifiers, mailbox labels, event references and optional `org` and `access` use 1–40 letters, digits, underscores or hyphens, starting with a letter. Use opaque local labels. Keep actual lookup keys in a separate protected map. The optional `label` distinguishes two sign-ins. Give all brands belonging to an organization the same `org` when counting reminders. Use the same `access` for profiles with shared sign-in. Set `hold` to a short reason when access, ownership or scope is unclear.
- Evidence confidence is `confirmed`, `likely` or `weak`. Choice is `keep`, `review` or `delete`. State is one of `found`, `waiting`, `received`, `processing`, `needs_user`, `cooling_off`, `paused`, `uncertain`, `bounced`, `refused`, `partial`, `reported`, `removed`, `not_found`, `erased`. A choice and a current state answer different questions. Do not overwrite one with the other.
- Each event has `at` (timestamp with timezone), `kind`, `ref` and optional safe `note`. Sort by time. References identify distinct events within a mailbox. Add a profile-specific reference for each verified outcome in a combined case. Do not duplicate reminder events for one outgoing message. Use `request` for a verified initial submission, `reminder` for a verified outbound reminder, `receipt` for an automatic response, `reply` for a substantive incoming answer, `bounce` for non-delivery, `uncertain` for uncertain submission, and `note` for other evidence. Use `outcome` with a note only for an explicit provider result. Attribute events to the right case. Owner-reported deletion stays separate.
- Optional `due` is the agreed earliest follow-up. Set `checked` only after a fresh full case check across all relevant mailboxes, original threads and Sent. Both are timestamps. Do not add a date if there is no approved reminder policy.
- Keep text short, without raw identifiers, email addresses, URLs, credentials or message bodies. The checks are a backstop, not a secret detector. Validate before saving. Keep the latest checkpoint and previous version until the updated file opens successfully.

## What the outputs mean

`check` counts unique profile rows, services, organizations, choices, states, and reminder outcomes. A provider with multiple reminders contributes one organization. The summary distinguishes later substantive responses, receipts, delivery issues and silence. Only matched post-reminder events count. Investigate previously missed replies from earlier dates separately. Present any address-level exceptions too.

`plan` lists **candidates for human or assistant review**, never approval to act. It holds shared sign-ins, unclear ownership, incomplete coverage, existing actions and premature reminders. Recheck live activity, cooldowns, dependencies and authorization immediately before any write. Never use a stale plan as a work queue.

## Local domain extractor

Only if the user already has a Google-style CSV and specifically wants to supplement discovery, offer the local helper. It requires a column named `url`. Keep the raw file on the user's own computer. Do not upload it into a hosted assistant or a shared drive. A user's manually prepared list is sufficient.

```sh
python3 scripts/domains.py /private/export.csv
```

It prints unique HTTP(S) hostnames only. It drops paths, query strings, usernames, passwords, notes, IP addresses, app-only entries and common local domains. Private subdomains can still identify people or employers. Review the output before sharing. Treat every hostname as a lead. Never attempt sign-ins from this list. Follow the password manager's instructions for securely removing the plaintext export when finished.
