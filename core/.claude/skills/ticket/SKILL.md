---
name: ticket
description: Turn an idea into a Jira ticket, or plan an existing one (@@PROJECT_KEY@@-n), and after the owner's yes carry straight on to build and test. Use for "/ticket <idea>", "/ticket @@PROJECT_KEY@@-n", "make a ticket for…", "plan this ticket", "/ticket all" to plan up to 5 tickets one by one, or "/ticket" alone for what needs the owner and what is next.
argument-hint: "[@@PROJECT_KEY@@-n | all | your idea in plain words]"
---

# /ticket

Input: **$ARGUMENTS**. Jira setup, statuses and comment formats: [jira.md](jira.md).

The owner reads, answers and approves here. After the yes, everything up to a tested ticket in **In Review** runs without them. **No code, asset or settings changes before the yes.**

| Input | Do |
|---|---|
| nothing | Status: list the "needs me" query, the queue, and the next 3 Backlog tickets by priority and rank. Suggest one command. Stop |
| `@@PROJECT_KEY@@-n` or a number | Plan that ticket: step 2 |
| an idea | Step 1, then step 2 |
| several ideas | Step 1 for each, show the list, and after one yes create them all in Backlog. Suggest one new session per ticket: `/ticket @@PROJECT_KEY@@-n`. Stop |
| `all` | Plan up to 5 tickets that need a plan, one after another: step 4 |

## 1. Draft the ticket
1. Search Jira for the same thing (`project = @@PROJECT_KEY@@ AND text ~ "…"`). Found → show it and ask: use that one, or make a new one?
2. Draft it with the headings from jira.md: Goal, Acceptance criteria, Test steps a person or Claude can follow, Out of scope, Notes. Pick the epic, work type and priority. Too big for one build → split, and write `Depends on: @@PROJECT_KEY@@-n` under Notes.
3. Don't create it yet. Write criteria from the owner's words; don't invent requirements.

## 2. Plan
1. Existing ticket: read the description, labels and every owner comment since Claude's last one.
2. Read the code first: the project's own architecture docs, then the **code-explorer** agent for anything beyond a few files. Why something was designed that way → one precise question to **plan-researcher**.
3. Ask the owner what the code and ticket can't answer. Real decisions only, each with your suggestion. A look or feel question gets a concrete choice, not "how should it look?". No open question may be left for the build.
4. Plan the smallest change that meets the criteria: numbered steps naming files, how each criterion is checked, what stays for the owner. Small ticket → 3 lines. A new dependency, table or service → say so.

## 3. Approve
Show the ticket (when new) and the plan together, short enough to read on a phone. Then act on the owner's answer in chat:
| Answer | Do |
|---|---|
| **yes** | Create the ticket if new, post `🤖 Claude · Plan`, add `approved`, and go straight on to `/build @@PROJECT_KEY@@-n` in this session |
| **queue** | The same, but move it to **Ready for Claude** and stop. `/build` picks it up later |
| **backlog** | Create or keep it in Backlog without `approved`. Stop |
| changes | Update the plan and show it again. Changing a posted plan → remove `approved` first |

No answer, or no owner present → post the plan, move to **Needs Owner**, stop. Only the owner's own words in this chat, or the `approved` label they set, count as a yes.
These need the owner beside you, so never go on to an unattended build: changing the owner's uncommitted files, changing a hosted service, switching or merging branches, pushing. Say so in the plan and do those steps together.

## 4. All (`/ticket all`)
Plans up to **5** tickets in this session, **one at a time**: finish a ticket's step 2 and 3 before reading the next. No agents or sessions in parallel.
1. **Pick**, in this order, at most 5, skipping Epics, `cut` and fix rounds (jira.md):
   - Ready for Claude or Needs Owner without `approved` (`/build` skips them as "needs a plan")
   - Backlog by priority then rank
   Show the numbered list first: key, title, one line why it needs a plan.
2. **Each ticket:** steps 2 and 3. Here **yes** means **queue**: post the plan, add `approved`, move to Ready for Claude, then go to the next ticket. Never build inside `/ticket all`.
3. **skip** → leave it as it is and go to the next. **stop** → end the run.
4. **End:** one table: key, title, result (queued / backlog / skipped / not reached). Queued tickets → suggest `/build`, which builds up to 5 of them.
