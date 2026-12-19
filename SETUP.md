# Connect your inbox

Start a **private** chat. Use a personal workspace for personal mail. Choose only accounts you control. You can start with one inbox and add another later.

Once connected, [copy the start message](README.md#try-it-in-a-new-chat). It covers personal inboxes, a read-only scan, one review and daily checks after approval where available. To narrow it, name the inboxes you want checked. If the chat cannot open GitHub, attach the [one-file guide](dist/account-cleanup.md) with the same message.

## ChatGPT

1. Open **Settings → Plugins**. On some versions you will see **Apps** instead.
2. Choose **Gmail** or **Outlook Email**, select **Connect** and sign in with the email provider. Review the permissions.
3. Go back to your chat and paste the [start message](README.md#try-it-in-a-new-chat).

[OpenAI’s account connection instructions](https://help.openai.com/en/articles/20001494-connecting-and-managing-app-accounts-in-chatgpt) · [Outlook Email](https://help.openai.com/en/articles/12512241-outlook-email-and-calendar-apps-in-chatgpt)

## Claude

1. Open **Connectors** in Claude’s settings or plugin area.
2. Add **Gmail** or **Microsoft 365** for Outlook. Complete the provider’s sign-in and review what you are sharing.
3. Enable the connector for your chat if needed. Paste the [start message](README.md#try-it-in-a-new-chat).

[Claude’s Gmail instructions](https://support.claude.com/en/articles/10166901-use-google-workspace-connectors) · [Microsoft 365](https://support.claude.com/en/articles/15183774-connect-to-microsoft-365)

## What happens if I paste just the link?

On 17 December 2026, we tried the public repository URL as the only message in a new, signed-out ChatGPT chat. It described the cleanup and asked which inboxes it could check. We stopped there. That test covered getting started. No mailbox was connected or scanned. Claude required a sign-in, so we could not verify its first reply.

## Let the assistant handle the batch

If you like the proposal, one reply such as “Approve B1, keep P03” covers the rest of that named list. The assistant can do the work allowed in the proposal. To pick individual profiles instead, you can say something like this in your private chat.

> Close P02 and P06 and ask for their personal data to be erased. Keep P01. Try the websites first. You can use the matching inboxes to contact verified support and handle routine replies. Get any step that needs me ready and continue with the other accounts.

Use your own IDs. Your chat may require a separate confirmation for a final action. Never paste passwords or access codes into the chat or the review.

**Optional permission for shops with several brands.** Add this sentence once if it suits you.

> For the accounts I approve, you can close a single personal account across all its brands if I haven’t marked any of them Keep and you’ve checked that nothing is still open at the other brands.

For example, the assistant can proceed when a second shop shows only a delivered order with no open return or balance. If a refund is still due, it leaves the account open and tells you why. You can change this permission at any time.

1. **Needs you** shows the step the assistant could not finish. Use the prepared tab if one is available. If there are several, give the profile ID when you say “done”.
2. **Partly done** shows services with a confirmed removal and a different open profile. The assistant keeps those registrations separate.
3. **What changed?** Ask this in the same chat to check replies. A closed support ticket alone does not prove that the account is gone.

## Optional changes to the plan

Open **Choose a next step** on any open profile. Pick a suggestion, type your own action or do both. Use **My next steps** to check the list. Select **Copy for chat** and paste your choices in your private chat. You can also use **Save choices** and attach the downloaded file. The page cannot email anyone or close an account.

If you only have a chat table, reply with the account ID and a letter or your own words. For example, “P03 B. P05, leave the shared family login alone.” You can skip any row.

In a phone preview without scripts, use the built-in filters and reply by ID in chat. Open the downloaded file in your browser to edit and export choices.

## If something is missing

- **The chat only describes GitHub.** Say “Use this guide to help me find my old accounts. Start with a read-only scan.” If it cannot read the page, save the [one-file guide](https://raw.githubusercontent.com/jeffreymooiweer/account-cleanup-skill/main/dist/account-cleanup.md) and attach it, or copy its text into the chat.
- **I cannot connect my inbox.** Availability varies by plan, account and administrator. You can share a short list of service names and mailbox nicknames instead. The assistant must say which inboxes it could actually check.
- **I have more than one email address.** Connect each supported account separately. If your app allows only one, finish a scan, save the private progress file and switch accounts. Ask the assistant to merge the lists and keep the addresses separate.
- **The chat cannot send or browse.** It can still prepare messages or give you the next steps. A draft is only a draft. Sign in or send from the correct address yourself.
- **I want to continue tomorrow.** Ask for a private progress file. In a new chat, attach that file with the guide and say “Check new replies and show me what changed.” Daily checks require a scheduling feature and your permission.
- **I am finished.** Save or delete your private files as you prefer. You can disconnect the mail service in your app settings. Review that service’s data controls separately.

## Optional installation

The link method works in a chat that can read the guide. Installation is useful if you want to reuse it often.

[Download account-cleanup.zip](https://github.com/jeffreymooiweer/account-cleanup-skill/raw/refs/heads/main/dist/account-cleanup.zip). Use this small ZIP rather than the green GitHub **Code** download, which includes the entire project. Review any downloaded skill before enabling it.

- **ChatGPT** — If your workspace has **Plugins → Skills → Add → Upload from your computer**, select the skill package. If the picker expects a folder, extract the ZIP and choose the folder containing SKILL.md. [Official instructions](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)
- **Claude** — With file creation and skills enabled, open **Plugins → Add → Upload plugin** and choose the ZIP. Some versions show **Customize → Skills → + → Create skill → Upload a skill**. [Official instructions](https://support.claude.com/en/articles/12512180-use-skills-in-claude)
- **Codex or Claude Code** — Copy the extracted `account-cleanup` folder to your personal [Codex skills directory](https://learn.chatgpt.com/docs/build-skills) or [Claude Code skills directory](https://code.claude.com/docs/en/skills).

## For people maintaining the project

The [register reference](account-cleanup/references/register.md) covers the optional local tools. Run `python3 -B -m unittest discover -s tests` for offline tests and `python3 -B tools/build.py` to rebuild the sample report, one-file guide, ZIP and checksums from a fixed list of source files. Use fictional data only.
