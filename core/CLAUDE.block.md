## Workflow: Jira in, tested commits out
Work is tracked in **Jira**, project **@@PROJECT_NAME@@** (`@@PROJECT_KEY@@`). Setup: [.claude/skills/ticket/jira.md](.claude/skills/ticket/jira.md). Guide: [docs/workflow/README.md](docs/workflow/README.md).

**Working branch: `@@WORKING_BRANCH@@`.** Every ticket commits here. `@@MAIN_BRANCH@@` is production: never push to it from here.

| Command | Does | Gate |
|---|---|---|
| `/ticket <idea>` or `/ticket @@PROJECT_KEY@@-n` | Turns an idea into a ticket, or reads one, and plans it. After the owner's yes it goes straight on to `/build` | No code before the yes |
| `/build [@@PROJECT_KEY@@-n]` | Without the owner: implement → `/verify` → `/review` → `/playtest auto` → commit locally → **In Review**. No ticket = the approved queue, max 5 | Approved plan, or a fix round |
| `/playtest [@@PROJECT_KEY@@-n] [auto@@if final@@\|final@@end@@]` | Tests the running app with the owner watching, or alone | No code changes |
| `/done [@@PROJECT_KEY@@-n]` | Work built outside `/build`, or ready to close: checks it, posts evidence to Jira, moves the status | Done only on the owner's "pass" |
| `/eod` | The day in chat, a message for a teammate, a kanban page | Read-only |
| `/verify`, `/review`, `/jira-sync` | Checks, reviewer agents, local Jira copy | Run by the commands above, or on their own |

- **One session per ticket.** In a queue, each ticket gets its own fresh helper agent: nothing from memory, everything read from Jira, files or tool results. Sessions share this checkout, so builds and tests take turns through `tools/claude/lock.sh`. Work in the main checkout, not a worktree.
- **Before editing code outside `/build`:** `tools/claude/lock.sh status`. Busy → wait.
- **Small requests in chat:** just do them, run `/verify`, and commit when the owner says.
- **Hard rules:** no secrets in git; never push, merge, change a hosted service or delete a ticket without the owner; never skip hooks; never call something done that you couldn't verify.
- **If sources disagree:** the owner's words in chat > the Jira ticket > the planning docs (`@@PLANS_PATH@@`).
