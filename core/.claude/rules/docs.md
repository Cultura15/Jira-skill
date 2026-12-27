---
paths:
  - "docs/**"
---

# Docs rules

- `docs/` is **reference only**: how the project is built, why, and how we work. Work items, status, test steps and history live in **Jira** (`@@PROJECT_KEY@@`), not here.
- `docs/jira/`, `docs/daily/` and `docs/playtests/` are written by `/jira-sync`, `/eod` and `/playtest`, and gitignored. Never stage them; never edit the first two by hand.
- Bugs found in a play test become Jira tickets; don't track their status in the report.
- Update a doc only when reality changed.
- Dates are `YYYY-MM-DD` and only for things that happened. Plain short sentences, tables for lists of facts. One focus per file.
