---
name: playtest
description: Test a Jira ticket or feature in the running app, with the owner watching or alone while they are away ("auto"), then write a report with screenshots in docs/playtests and update the ticket. Use for "/playtest", "test this with me", "run the test while I'm away".
argument-hint: "[@@PROJECT_KEY@@-n | feature] [auto@@if final@@ | final@@end@@]"
---

# /playtest

Scope: **$ARGUMENTS**. Jira setup: [../ticket/jira.md](../ticket/jira.md).

**Add-ons:** read every other `.md` file in this skill's folder first. They say how to run and drive this project's app and replace section 2 where they differ.

| Call | Do |
|---|---|
| `@@PROJECT_KEY@@-n` or a feature | With the owner watching |
| nothing | With the owner: go through the In Review tickets one by one, in priority order |
| `@@PROJECT_KEY@@-n auto` | Alone. Also the last check inside `/build` |
| `auto` | Alone: every In Review ticket without a `🤖 Claude · Test` comment newer than its last commit, at most 5, each in a fresh helper agent (section 5) |
@@if final@@| `@@PROJECT_KEY@@-n final` | With the owner, on @@FINAL_WHERE@@ |
| `final` | With the owner, on @@FINAL_WHERE@@: every **@@FINAL_COLUMN@@** ticket, one by one in priority order, on one build |
@@end@@
**No code changes here.** Note the bug and go on (`/build` does the fixing).

## 1. Prepare
1. From the ticket's **Test steps** and **Acceptance criteria**, pick 5–10 steps, most important first. Each needs an expected result you can check.
2. Unmerged paths in git → stop.
3. **Lock:** outside `/build`, take it with `tools/claude/lock.sh acquire <@@PROJECT_KEY@@-n or playtest>` and release it at the end, also after a failure. Taken → a build is changing the code: wait for it as `/build` does.
4. Note which backend the app uses. Alone, never test against production. Use the account that is already signed in. Never type a password: signed out → with the owner, they sign in; alone → those steps are **not tested**.

## 2. Run the app
Start it with: @@RUN_APP@@
1. Drive it as a user would: real clicks, taps and typing, through the browser tools or whatever fits the app. For a command-line tool or API, run the real command or request. Don't call the feature's own functions to get past a broken button: that hides the bug.
2. Wait for a state with a time limit, not a fixed sleep.
3. After each step check the state and the logs, and take a screenshot ([../done/evidence.md](../done/evidence.md), Capture). Look at the picture before you write "pass".
4. Stop what you started at the end, also after a failure.

The app can't be started or driven → alone: every step is **not tested**; with the owner: read the steps out and let them do it.

**With the owner:** say in one line what you'll do and what should happen, then what happened. Ask about look, feel, sound and timing, one question at a time.
**Alone:** never ask. Look, feel, sound and timing are **owner to judge**: attach the screenshot and write the question in the report.
@@if final@@
**On @@FINAL_WHERE@@** (`final`): the ticket's `(final)` criteria first, then its main Test steps. The build must contain the ticket's last commit; say so when it's older. The owner does the steps; you read them out, watch the logs and write down what they say. A step passes only when the owner says so.
@@end@@
## 3. Report
Folder `docs/playtests/<YYYY-MM-DD>-<@@PROJECT_KEY@@-n or topic>/`: `report.md`, one page, plus at most 6 marked screenshots that prove a step ([../done/evidence.md](../done/evidence.md), Mark). Full-size ones stay in `Logs/playtests/`. No personal data, emails or keys in a screenshot. A second run on the same day replaces the first.
```markdown
# Test: <title> (@@PROJECT_KEY@@-n) · <date>
Mode: … · Backend: … · Commit: <hash, or "before commit">
**In short:** 1–3 sentences.
| # | Step | Expected | Result | Screenshot |
|---|---|---|---|---|
## Bugs
1. What happens · how to repeat · ticket
## Questions for you
1. One decision, with my suggestion
## Not tested
```
Result: pass, fail, owner to judge, not tested.

## 4. Update Jira
1. Post `🤖 Claude · Test`: the summary, result counts, questions and the report path, with the marked screenshots in the comment ([../done/evidence.md](../done/evidence.md), Post to Jira).
2. A bug that breaks this ticket's criteria, or that the owner wants fixed, belongs to this ticket. Any other → "Tickets Claude creates" in jira.md.
3. **Alone:** the ticket stays in **In Review**. A clean run is not Done.
4. **With the owner:** they say **pass** in this chat → move it as "What the owner's pass does" in jira.md says. They say what's wrong or want a follow-up fix, also in a later answer to a report's questions → write it as a comment in their words, move to **Ready for Claude** even when the rest passes, and offer to run `/build @@PROJECT_KEY@@-n` now.
5. Never stage the report folder: `docs/playtests/` is gitignored.

## 5. `auto` without a ticket: one helper per ticket
This session only coordinates; a helper does the testing, so every ticket starts with a fresh context. One after another, never two at once.
1. Take the lock as `playtest` (section 1), then read Jira and list the tickets, by priority then rank, at most 5. Note `git rev-parse HEAD` and `git status --porcelain`.
2. Per ticket, start one `general-purpose` agent. Its prompt: the ticket key; "read `.claude/skills/playtest/SKILL.md` and its add-ons, and do `/playtest @@PROJECT_KEY@@-n auto`, sections 1-4, for this ticket only; the coordinator holds the lock: don't acquire or release it, and don't start another agent"; no code changes and no commits; the paths that were already modified.
3. The helper returns at most 10 lines: result counts, bugs, questions, report path.
4. **Check it, don't believe it:** the report and its screenshots exist and are newer than the start; the ticket has a new `🤖 Claude · Test` comment and is still In Review; HEAD and `git status` are as noted.
   - Something is missing → send the same helper back once with exactly what. Still missing → report that ticket as **not tested**, with the reason.
   - A tracked file changed → don't revert it: stop the run and tell the owner which file.
   - The same environment failure on two tickets in a row → stop the run.
5. Release the lock, also after an error. Report one line per ticket: result, bugs, what the owner must judge.
