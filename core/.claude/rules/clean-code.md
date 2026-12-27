---
paths:
  - "**/*.{cs,js,jsx,mjs,ts,tsx,py,sh,go,rs,java,kt,swift,rb,php,c,cpp,h,sql}"
---

# Clean code

Applies to every line written or changed. Code reads top to bottom like a short story.

## Variables and scope
- Declare a variable right before its first use, never in a block at the top of a method.
- Keep scope as narrow as possible: inside the `if`/loop that uses it, a local instead of a field, a field instead of a static.
- One variable, one meaning. Don't reuse it for something else later in the method.
- Prefer `readonly`/`const` when the value never changes. Inline a variable used once unless its name explains something.

## Order and flow
- Write in reading order: a type's fields, then constructor and lifecycle methods in the order they run, then public members, then private helpers **below their first caller, in the order they are called** (step-down rule).
- Inside a method, blocks follow the sequence they run: guard clauses and early returns first, then the main path. No deep nesting when an early return works.
- Keep related lines together; separate steps with one blank line, not with comments.

## Comments
- Few comments. The code says *what*; a comment says only a *why* the code can't: a platform quirk, a security reason, a workaround, a rule from the plan.
- No comments that restate the code, narrate steps (`// Step 1`, `// Get the user`), or mark sections (`// ---- session ----`).
- No history breadcrumbs (`(PROJ-12)`, `review #5`, `was empty until…`). Git and the Jira tickets keep history.
- Doc comments only on public types/members whose purpose isn't obvious from the name, one or two lines.
- No commented-out code, no `TODO` without a Jira key.

## Avoid AI slop
- No defensive checks for things that can't happen (null checks on values just assigned, try/catch that only rethrows or logs and swallows without reason).
- No wrappers, interfaces, helpers or parameters that are used once and add nothing. Three similar lines beat a premature abstraction.
- No over-long names (`currentlySelectedUserProfileDataModel`) and no cryptic ones (`x2`, `tmp`); short loop/lambda names (`i`, `e`, `r`) are fine in a few-line scope.
- No dead code, unused imports, unused parameters, or placeholder values left "for later".
- No emoji, banner art, or chatty log/error text. User-facing text is plain and short.
- Don't repeat the same logic in two places: reuse the existing helper before writing a new one.

## When changing existing code
- Clean only what the task touches, plus obvious slop in the same method. Bigger clean-ups are their own task.
- Behaviour stays the same. Never rename public API, serialized fields, file paths or JSON/DB field names as part of a clean-up.
