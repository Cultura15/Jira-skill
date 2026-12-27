---
name: eod
description: End-of-day summary - what was done today across all sessions, what needs the owner and what's next, in chat, with a ready-to-send message for a teammate and a kanban page in docs/daily. Use for "/eod", "end of day", "sum up today", "what did you do today".
argument-hint: "[YYYY-MM-DD] [for <teammate>]"
---

# /eod

Scope: **$ARGUMENTS** (default today, any teammate). Jira setup: [../ticket/jira.md](../ticket/jira.md). Read-only: no commits, no ticket changes, nothing sent.

1. **Facts:** `node tools/claude/eod_day.mjs facts [date]` gives the day's commits, play tests, uncommitted count and two JQL queries.
2. **Jira:** run both queries with `searchJiraIssuesUsingJql`, `maxResults: 100`, every page.
   - `board`, fields `["summary","status","priority"]` → write `board.tsv` in the scratchpad, in the order returned: key, status, priority, title, separated by tabs. The tool saved its result to a file → pass that file instead, as `.json`.
   - `moved`, fields `["summary","status"]` → the keys for `moved` below. Read today's `🤖 Claude` comments on them: they say what other sessions did.
3. **Notes:** write `notes.json` in the scratchpad:
   ```json
   {"headline": "One sentence: the day's main result",
    "did": ["Result, not activity (@@PROJECT_KEY@@-n)"],
    "needsOwner": ["One decision or test each (@@PROJECT_KEY@@-n)"],
    "next": ["In board order (@@PROJECT_KEY@@-n)"],
    "moved": ["@@PROJECT_KEY@@-n"],
    "message": "Text for the teammate"}
   ```
   - At most 6 lines per list. Only what commits, Jira, reports or this chat show. Built but not tested, or not committed → say so.
   - **Message:** 3–6 short plain sentences that make sense without this chat: what changed for them, what's next, what you need from them. No ticket keys without a name, no local paths, keys, emails or costs. The owner's voice. Ask nothing of the teammate that the owner hasn't decided.
4. **Page:** `node tools/claude/eod_day.mjs page <notes.json> <board.tsv> [date]` writes `docs/daily/<date>.html` (gitignored; a second run the same day replaces it). A past date shows that day's commits, but the board as it is now: say so.
5. **Chat:** headline, the three lists, the message in a code block so it can be copied, and a link to the page. Attach the page with SendUserFile when that tool exists.

Never send the message: the owner does.
