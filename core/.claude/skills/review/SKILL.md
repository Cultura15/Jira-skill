---
name: review
description: Review the current change for a Jira ticket (@@PROJECT_KEY@@-n) with reviewer agents; check findings against the code and report blockers, majors and leftovers.
argument-hint: "[@@PROJECT_KEY@@-n]"
---

# /review

Ticket: **$ARGUMENTS** (default: the ticket being built in this session).

1. Collect the change. On `@@WORKING_BRANCH@@` the task is still uncommitted: `git diff HEAD --stat` plus untracked files. On a task branch: `git diff @@MAIN_BRANCH@@...HEAD --stat` plus uncommitted changes.
2. Run `/jira-sync @@PROJECT_KEY@@-<n>`: the reviewer agents have no Jira access and read the local copy.
3. Launch in parallel (one message):
   - **code-reviewer** with the ticket key (it reads the ticket's goal, criteria and Claude's Plan comment) and the base branch.
   - **security-reviewer** too if the diff touches sign-in, sessions, permissions, the database, server code, networking, config, scripts, or anything with keys and tokens.
4. Check each finding against the code yourself; drop the ones that don't hold up.
5. List the remaining findings: severity, file:line, resolution.
6. In a live session show the owner blockers and majors first, each with a proposed fix, plus architecture impact. Inside `/build`: fix every blocker and major yourself (max 2 rounds, `/verify` after code fixes) and list minors/nits under "Left over" in the Done comment.
