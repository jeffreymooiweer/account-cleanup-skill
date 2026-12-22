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

## Choose what to keep

[Try the demo](https://account-cleanup-demo.jeffersonmouze.chatgpt.site/) or [see both screenshots](README.md#choose-what-stays). The demo uses made-up accounts. Use the private HTML file from your own chat for real choices.

1. **Find a service.** Search by name. Open **More filters** to choose an inbox, status or saved decision.
2. **Choose Keep, Review or Delete.** Review leaves the account alone. The **Suggested** filter lets you select several together. Open **Choose a next step** for a suggestion or your own instructions.
3. **Return your choices.** Use **Copy for chat** and paste, or **Save choices** and attach the downloaded file in the same private chat. Save before closing the page.
4. **Approve the list.** If the summary looks right, say “Go ahead with the accounts I marked Delete.” A website or your chat may still ask for a final confirmation.

On a phone, download the HTML file and open it in your browser if the preview only shows filters. You can also say “Keep Northwind Books on Outlook and close the one on Gmail.” If you use the offline demo, unzip it first and open **Account overview.html**.

## While the assistant works

- **Needs you** shows steps like approving a sign-in. Finish the step, then say which service is ready.
- **Partly done** shows a service where one account is gone and another is still open.
- **Stay signed out** warns you when signing in could undo deletion. Wait for the confirmation email.

If several brands share a login, the assistant checks for protected brands, open orders, refunds, subscriptions and balances. The review names each affected brand. If another brand turns up later, that account waits for you. You can approve the rest of the list in one reply.

> Close the shared Pine and Reed account shown in the review. Keep the other logins as they are.

**Keep your overview private.** Copies and downloads are readable by anyone with access to them. Use a private device and an encrypted folder. Avoid shared clipboard history. The overview records preferences. Confirm the exact list in your chat before anything is sent or changed.

## What can the skill access?

The skill pre-approves no tools. Your chat app controls access to the inboxes and browser you connect. Choose only the personal inboxes you want searched. For a read-only review, stop at the list. You can also use a redacted inventory and keep mail access disconnected.

The optional local tools read files you select. The review tool writes new private files. The domain extractor only prints site names. Neither tool signs in to websites, contacts companies or deletes accounts. The offline overview uses your clipboard only when you choose **Copy for chat**. Your assistant needs separate access and your confirmation to send requests or change accounts.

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

The source folder works across assistants. The ZIP also includes optional Codex display settings from [openai.yaml](tools/openai.yaml). The [register reference](account-cleanup/references/register.md) covers the optional local tools. Run `python3 -B -m unittest discover -s tests` for offline tests (include Node.js on PATH for the clipboard test) and `python3 -B tools/build.py` to rebuild the sample report, one-file guide, ZIP and checksums from a fixed list of source files. Use fictional data only.
