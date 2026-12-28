---
name: build
description: Build approved Jira tickets (@@PROJECT_KEY@@) without the owner - implement, verify, review, test the running app, commit locally, write a test report and move the ticket to In Review. One ticket (/build @@PROJECT_KEY@@-n) or the whole approved queue (/build). Also for "work through the approved tickets".
argument-hint: "[@@PROJECT_KEY@@-n]"
---

# /build

Ticket: **$ARGUMENTS**. Nothing given = the approved queue, at most **5** tickets. Jira setup and comment formats: [../ticket/jira.md](../ticket/jira.md).

**Add-ons:** read every other `.md` file in this skill's folder first. Each adds checks and rules to the sections below for one part of the stack.

**The owner may be away. Never guess and never wait for an answer:** a question goes on the ticket (section 6). Don't use AskUserQuestion here.

**Who does what:** `/build @@PROJECT_KEY@@-n` does sections 1-7 in this session. The queue gives every ticket a fresh context: this session only coordinates (section 8), and a helper agent does sections 3-6.

**After a compaction,** don't trust the summary: read this file, the ticket with its comments, `git status` and `tools/claude/lock.sh status` again before going on.

## 1. Gate
Any failure → change nothing, say why, stop.
1. The branch is `@@WORKING_BRANCH@@` and this is the main checkout, not a git worktree (`git rev-parse --git-dir` equals `--git-common-dir`). Never switch branches.
2. No unmerged paths in `git status --porcelain`.
3. Jira answers.
4. **Lock:** `tools/claude/lock.sh acquire <name>`; the name is the ticket, or `queue` when none was given. One build or test at a time, because every session shares this folder. The lock belongs to this session: never release one that lock.sh says isn't yours.
   - Exit 1 (busy): in a session, run `tools/claude/lock.sh wait <name>` in the background, tell the owner what is ahead, and go on when it finishes with exit 0. Under `claude -p`: stop.
   - Exit 2 (lock older than 4 h): a session probably died. Its half-done files may still be there: stop and tell the owner.
5. **Baseline:** note `git status --porcelain` now that you hold the lock. Those paths are the owner's: never stage, stash, revert or edit them. The ticket needs one → section 6.

## 2. Pick
Only with the lock in hand: another session may have built tickets while this one waited, so read Jira now, not from memory.
- One ticket: still in Ready for Claude, or just approved in this chat; else release the lock and say who has it or that it's built. It needs a Plan comment and `approved`, or it's a fix round (jira.md). Otherwise → `/ticket @@PROJECT_KEY@@-n`.
- Queue: the queue query, `approved` or fix rounds only, by priority then rank. List the rest as "needs a plan". Skip a ticket whose `Depends on` ticket isn't in In Review or later. Then `tools/claude/lock.sh rename queue @@PROJECT_KEY@@-n`. Nothing left → release the lock, section 7.
- Read the ticket and the owner's comments again, then move it to **In Progress (Claude)**.

## 3. Implement
Follow the plan in order and the `.claude/rules/` that load for the files you touch.
- Generated files → change the generator and run it again, never the output.
- Anything on a hosted service (database push, deploy, secrets) is the owner's call: list the command in the Done comment.
- The code changed since the plan: small difference → adapt and mention it. The plan no longer fits, or the scope grows → section 6.

## 4. Check
1. `/verify`. An error or failing test you can't fix in 3 attempts → section 6.
2. `/review`. Fix every blocker and major, then `/verify` again. At most 2 rounds.
3. `/playtest @@PROJECT_KEY@@-n auto`. Fix what fails, then repeat 1 and 3. At most 2 rounds; still failing → section 6.
   A step that couldn't run is **not tested**, never a pass, and doesn't stop the ticket.
4. Update `docs/` only where reality changed. A difference from the plan goes in the Done comment.

## 5. Hand over
1. Commit this ticket's files, naming every path, in the format from jira.md. No need to ask: the approved plan is the OK. Never secrets, logs or build output. Never push, never `--no-verify`.
2. Post `🤖 Claude · Done`, with one line of proof per acceptance criterion as in `/done` section 3, move to **In Review**, run `/jira-sync @@PROJECT_KEY@@-n`.
3. Problems you saw outside this ticket → "Tickets Claude creates" in jira.md.
4. `tools/claude/lock.sh release @@PROJECT_KEY@@-n` (a helper leaves this to the coordinator).

## 6. Stuck
1. This ticket's own uncommitted files only: `git stash push -u -m "claude @@PROJECT_KEY@@-n" -- <paths>`. Never a bare `git stash`. On a later pickup, pop that entry first.
2. Post `🤖 Claude · Blocked` with one clear question and your suggestion, move to **Needs Owner**, release the lock (a helper leaves this to the coordinator).

## 7. Finish
Always release the lock, also after an error. Then report, short enough for a phone: ticket · result · play test (passed / failed / not tested) · what the owner must do. Attach the test report and its best screenshots with SendUserFile, and send one PushNotification, when those tools exist.

## 8. Queue: one helper per ticket
For each ticket, at most 5, one after another, never two at once:
1. Do sections 1 and 2 here. Note `git rev-parse HEAD` and the baseline paths.
2. Start one `general-purpose` agent. Its prompt: the ticket key; "read `.claude/skills/build/SKILL.md` and its add-ons, and do sections 3-6 for this ticket only; the coordinator did sections 1 and 2 and holds the lock: don't acquire, rename or release it, and don't start another build"; the baseline paths it must not touch. Don't retell the plan: the helper reads the ticket and its comments itself.
   - **Always a new helper**, never one that already did another ticket, and never a `fork`: both bring old context along.
   - **Nothing from memory.** Add to the prompt: names, numbers, prices and paths come from a file, Jira or a tool result read in this context. Can't find it → say "not found" and use section 6, never fill the gap.
3. The helper returns at most 15 lines: result, commit hash, test counts, play test, files left uncommitted, questions. Every claim names its proof: test output, commit or screenshot path. What isn't on the ticket is lost when it ends, so its Done or Blocked comment must hold everything, including differences from the plan.
4. **Check it, don't believe it:** the commit exists after the noted HEAD and names the ticket; test output is newer than the start and has the same counts; `git status` shows only the baseline; the ticket has a new Done or Blocked comment and the matching status. Open the screenshots yourself.
   - Something is missing → send the same helper back once with exactly what. Still missing → section 6 here, and say what couldn't be proven.
   - The helper died → don't finish its work from memory: section 6 here, for the files that aren't in the baseline.
5. `tools/claude/lock.sh release @@PROJECT_KEY@@-n`, then start again at section 1, step 2 for the next ticket. Skip tickets that depend on a blocked one. The same failure on two tickets in a row is an environment problem: stop the run.

After 5 tickets stop, report, and suggest a new session with `/build` for the rest: it starts from Jira and git alone.

Keep one line per finished ticket here for section 7; don't read the helper's code or logs into this session.

## Never here
Push, merge, open PRs, move a ticket past In Review, delete tickets, change a hosted service, switch branches.
