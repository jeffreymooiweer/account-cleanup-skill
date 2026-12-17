# Follow-up and reporting

## Reconcile a check

1. Load the last successful cutoff per mailbox, all pending profiles, existing exclusions and cases. Recheck a short overlap for late indexing. Include read and unread mail, archived folders, junk, delivery reports, Sent and drafts. Finish pagination before advancing the checkpoint. If one mailbox fails, preserve its previous cutoff, report the gap and check the others.
2. Match by receiving mailbox and verified service first. Compare conversation, ticket, reference, quoted request, original recipient, related domains and timestamps. Some providers open a new thread, switch ticket systems or reply in another language. Look for answers sent before the reminder too. Remove quoted history and signatures when deciding what the newest sender actually said.
3. Translate important details into everyday language. Distinguish the affected profile from the organization's general policy. If several profiles could match, hold the update for review. A receipt, confirmation of a request, survey, security code, regular marketing message or subscription cancellation is insufficient proof of erasure.
4. Save the original event once. A repeated delivery or the same thread found by a different search is not another completed account. Keep previous evidence when a later message supersedes it. Record the observed result separately from what you inferred.
5. Handle permitted routine replies in the original conversation, from the correct mailbox, after checking Sent again. For an extra condition outside scope, summarize it in one question and continue independent work. If the user must act, state exactly what they should see. Never record private confirmation URLs.
6. Recompute totals from current unique profiles. Report new events, progress since the last check, blocked items, and the next step. Save an updated checkpoint even when the answer is “no changes.”

## Classify what happened

| Evidence | Status | Next step |
| --- | --- | --- |
| Draft or unsubmitted form | Found or needs user | Verify before sending |
| Sent or submitted with proof | Waiting | Watch for delivery and responses |
| Automated receipt or queue number | Received | Follow the case, exclude from silence |
| Agent says processing or promises completion | Processing | Wait for that deadline |
| Human answered with instructions | Needs user or processing | Act on the instructions if authorized |
| Temporary deactivation or grace period | Cooling off | Avoid login and check after the period |
| Provider or browser blocks action | Paused | Record reason, device and earliest retry |
| Timed out with unknown outcome | Uncertain | Reconcile before any retry |
| Undeliverable | Bounced | Verify alternative contact |
| Provider declines | Refused | Record why and any official alternative |
| Unsubscribed, partially erased or anonymized | Partial | Track remaining scope separately |
| Provider explicitly found no account | No account | Close this lead without counting a deletion |
| Owner reports deletion | Owner reported | Keep distinct from provider confirmation |
| Old customer file destroyed | Records erased | Count as an erased archive, separately |
| Provider confirms permanent deletion | Removed | Close this profile and suppress follow-ups |

If the user treats a confirmed closure as sufficient, do not request additional confirmation. Record any disclosed retention without inferring that all backups disappeared. A public search snippet can outlive a removed page. It does not reopen a closed account.

## Reminders without duplicates

Only send reminders with authorization. Establish a date or waiting period with the user, and respect promises, deadlines, cooling-off periods and local time. If there is no agreed date, propose one rather than sending.

Before any reminder, search the full history again for each profile, from before the first request through the present. Look across mailboxes, aliases, Sent, spam, ticket portals and form receipts. Check support vendors, original and changed subjects, and alternate senders. A request to log in is a response. An old bounce, an automated receipt or an unresolved verification step excludes a profile from a “no reply” batch. Investigate these separately.

Prepare a dry run with profile IDs, the last actual contact, evidence of delivery, gaps and reasons for exclusions. Recheck for a new reply immediately before sending. Send once per authorized profile and case. A second reminder needs explicit permission. If the original thread is unavailable, state the uncertainty. Never retry a send whose result is unknown.

> Hello, I am following up on my request of [date] under [reference]. Could you let me know whether you received it and whether you need anything from me? Thank you.

## Count the right thing

- Keep separate totals for **services**, **profiles**, **requests**, **messages**, and **organizations**. A provider with two closed accounts and one pending account contributes two confirmed removals and one pending profile.
- For a reminder batch, compare replies with the exact send time for each profile. Count each organization once, even if it received several reminders. Report which registration addresses are still waiting. Label automatic receipts separately. Do not assign causal credit to the reminder when only the timing is known.
- Disclose previously missed replies as corrections. Exclude unrelated mail, quoted text, outbound mail and delivery failures from response totals. A pending case with a human reply belongs under answered.
- Use one compact table with service, masked profile, outcome, and who acts next. For hundreds of profiles, show changes and a filtered private report. Make the coverage cutoff and any inaccessible mailboxes visible.

## Keep the choices current

On every refreshed overview, show the saved next step and a fresh set of two to four realistic alternatives plus **Write your own** for each open case. Use the same ID in the HTML and chat. If an answer arrives, replace obsolete suggestions such as “find a contact” with choices that address the answer. Preserve a pause or limit the user wrote. Keep protected and finished profiles locked. Never treat a next-step choice as evidence of a send, a reply or a completed deletion.

## Scheduling and handover

A skill runs when invoked. If the user requests daily monitoring, check for an existing job first. Use the host scheduler if available. Verify the actual schedule, timezone, private checkpoint access and stop condition. Limit actions to the approved set, observe revocations and stop when resolved or cancelled. Report new outcomes or required user actions. If scheduling is unavailable, leave a resume prompt with the current checkpoint instead of promising background work.

A handover needs the status register, coverage gaps, exclusions, authorized batch scope, last successful checks, next deadlines, and how to locate each original conversation using the private mailbox map. Keep it in user-controlled private storage. A new host must establish its own permissions before acting.
