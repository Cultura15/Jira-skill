---
name: jira-sync
description: Refresh the local read-only copy of the @@PROJECT_KEY@@ Jira project in docs/jira/ (gitignored). One ticket, or everything.
argument-hint: "[@@PROJECT_KEY@@-n | all]"
---

# /jira-sync

Scope: **$ARGUMENTS** (default `all`). Jira setup: [../ticket/jira.md](../ticket/jira.md).

`docs/jira/` is a **copy**, gitignored, never edited by hand. Jira is the source of truth: if they disagree, Jira wins and this command fixes the copy.

1. **Fetch** with `searchJiraIssuesUsingJql`:
   - JQL: `all` → `project = @@PROJECT_KEY@@ ORDER BY key ASC`; one ticket → `key = @@PROJECT_KEY@@-<n> OR key = <its epic>`.
   - `fields`: `["summary","status","issuetype","parent","labels","priority","updated","description","comment"]`, `responseContentFormat: "markdown"`, `maxResults: 20`.
   - Page until the response says there are no more (`isLast: true`, or `pageInfo.hasNextPage: false`; pass `nextPageToken` / `endCursor` back).
   - The result is large: save each page's JSON to the scratchpad (`page1.json`, …) instead of reading it inline. If the tool already saved it to a file, use that file.
   - A ticket whose comment block is truncated → read it alone with `listJiraIssueComments` and add those comments to its entry before writing.
2. **Write** with the script (one file per ticket, epics with a `## Tickets` table, `README.md` index with **Needs you**, **Queue** and each epic's open tickets):
   ```bash
   python3 -I tools/claude/jira_sync.py <page1.json,page2.json> docs/jira all    # full sync: also rewrites README.md, deletes files of removed tickets
   python3 -I tools/claude/jira_sync.py <page1.json> docs/jira                   # one ticket: rewrites only the fetched files
   ```
3. Never stage `docs/jira/`. Report the script's line: files written, Needs-you count, anything removed.
