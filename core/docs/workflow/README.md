# How we work: Jira in, tested commits out

All work is a ticket in Jira, project **@@PROJECT_NAME@@** (`@@PROJECT_KEY@@`) on `@@JIRA_SITE@@`. You decide and judge; Claude does the rest on the `@@WORKING_BRANCH@@` branch. "Owner" means you.

## A usual day
1. **Morning:** `/ticket` shows what needs you and what's next.
2. **Per ticket, in a new session:** `/ticket @@PROJECT_KEY@@-12`, or `/ticket` and your idea. Read the plan and reply:
   - **yes**: build it now
   - **queue**: approved, build it later with `/build`
   - **backlog**: keep it for another day
   - or say what to change
3. **Leave.** Claude builds, checks, reviews, tests, commits (not pushed) and moves it to **In Review**, with a report and screenshots in `docs/playtests/`.
4. **Test it:** `/playtest @@PROJECT_KEY@@-12`, or read the report and try it yourself. Say **pass**, or what's wrong: Claude fixes it without a new plan.
@@if final@@5. **Test on @@FINAL_WHERE@@**, a few tickets at once: `/playtest final`. Say **pass** → Done, or what's wrong.
@@end@@
Before you leave for the day: `/eod` sums it up, with a message for a teammate and a page in `docs/daily/`.

Several sessions can plan at once. Builds and tests take turns, because there is one folder. Plan at most about 5 tickets ahead: each build changes the code the next plan was based on.

## The board
| Column | Meaning | Type |
|---|---|---|
| Backlog | Ideas and later work. `from-claude` = a bug or follow-up Claude found; plan it or delete it | `/ticket @@PROJECT_KEY@@-n` |
| Ready for Claude | Approved, waiting to be built | `/build` |
| In Progress (Claude) | Being built | |
| Needs Owner | A question or a plan to approve. Read the last 🤖 comment and answer | `/ticket @@PROJECT_KEY@@-n` |
| In Review | Built and tested by Claude as far as it can. Your turn | `/playtest @@PROJECT_KEY@@-n` |
@@if final@@| @@FINAL_COLUMN@@ | Passed in review. Your turn, on @@FINAL_WHERE@@ | `/playtest final` |
@@end@@| Done | You passed it | |

To approve a plan from Jira instead of chat: add the label `approved` and move it to Ready for Claude.

## When you're away
- Leave the computer awake, on `@@WORKING_BRANCH@@`, with no merge conflicts, and signed in to a test account in the app.
- Your own uncommitted files are safe: Claude never stages, stashes or changes them.
- From a terminal: `tools/claude/run.sh` (logs in `Logs/build/`, spending limit `BUILD_BUDGET_USD`, default 25).
- "Busy" but nothing is running? See `tools/claude/lock.sh status`. Clear it from your own terminal with `tools/claude/lock.sh release <ticket>` after checking for half-done files.

## Always yours
Push, merge, hosted database pushes and deploys, deleting tickets, and the final "pass".
