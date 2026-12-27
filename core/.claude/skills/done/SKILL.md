---
name: done
description: Take finished work to Done - tie it to its Jira ticket (@@PROJECT_KEY@@), check it end to end, post marked-up screenshots as evidence to Jira and move the status. Use for "/done", "/done @@PROJECT_KEY@@-n", "close this ticket", "wrap up this work", "post the evidence to Jira".
argument-hint: "[@@PROJECT_KEY@@-n] [auto]"
---

# /done

Scope: **$ARGUMENTS**. Jira setup: [../ticket/jira.md](../ticket/jira.md). Pictures: [evidence.md](evidence.md).

For work that is already built: in this chat, by hand, or by `/build`. Nothing built yet → `/ticket`.
`auto` = the owner is away: never ask; questions go on the ticket.

## 1. Tie the work to a ticket
1. Look at the work: `git status --porcelain`, and commits not pushed yet without a key (`git log origin/@@WORKING_BRANCH@@..HEAD --format='%h %s' | grep -v '@@PROJECT_KEY@@-'`).
2. Ticket given → check that the changes fit its goal. Not given → match by files and topic with a Jira search, and take this chat into account.
3. Group what's left by topic, one ticket per topic. No ticket fits → show the title, goal and epic, and create it after the owner's yes. `auto` → leave it and list it as "no ticket".
4. Files that belong to no ticket, or that the owner changed, stay untouched. List them. Never rewrite old commits to add a key: name the commits in the comment.

## 2. Check end to end
Skip a check only if its result is newer than the last change to these files.
1. `/verify`: checks, tests, each acceptance criterion.
2. `/review`, if code changed.
3. `/playtest @@PROJECT_KEY@@-n`, with `auto` when the owner is away. It captures and marks the evidence, writes the report and posts it to the ticket.

Docs or tools only → no play test: run the thing itself, and use its output as evidence.
Something fails → small and in this ticket's scope: fix it and check again, at most 2 rounds. Otherwise post it as **Blocked**, move to **Needs Owner** and stop.

## 3. Evidence on the ticket
Every acceptance criterion gets one line in the `🤖 Claude · Done` comment: **pass** with a picture, test name or command result; **fail**; **owner to judge**; or **not tested** and why. A criterion without proof is not a pass.
`/playtest` already posted the pictures → refer to that comment, don't upload them again.

## 4. Commit and move
1. Not committed yet → show the file list and ask. An approved plan (`approved`) is already the OK. Format in jira.md, never push.
2. Status:

| Situation | Move to |
|---|---|
| The owner said **pass** in this chat | As "What the owner's pass does" in jira.md says |
| The owner wants a follow-up fix, even when the rest passes | **Ready for Claude**, with the fix as a comment |
| All checked, the owner hasn't judged it | **In Review** |
| A failed criterion or a question | **Needs Owner** |

3. The owner is here and it's In Review → show the evidence and ask: **pass**, or what's wrong? Pass with untested criteria → name those once, then follow their answer and write it in the comment.
4. `/jira-sync @@PROJECT_KEY@@-n`. Report: ticket · status · evidence count · not tested · files without a ticket.

## Never here
A status past In Review without the owner's "pass", push, merge, changing a hosted service, deleting tickets.
