---
name: optimize-one
description: Make exactly one of our 3D models lighter without the owner, in its own fresh context - the worker that /optimize-model auto starts for each model. Use for "/optimize-one Bench". With the owner present, use /optimize-model instead.
argument-hint: "<item in targets.json>"
---

# /optimize-one

Model: **$ARGUMENTS**. Exactly one, named as in `tools/claude/models/targets.json`. Missing or unknown → `stopped`.

Read [../optimize-model/SKILL.md](../optimize-model/SKILL.md) and follow its steps 1-6 for this model, with its limits. Differences, because nobody is there:

- **`round 2`** in `Inventory()` → follow "Round 2" in [../optimize-model/targets.md](../optimize-model/targets.md). `done` → `skipped`.
- **Never ask and never wait for an answer.** Where the steps say ask, or tell the owner → undo and end with a result.
- **Lock:** `tools/claude/lock.sh status` shows this model's name → the runner holds it for you: don't acquire or release. Free → acquire and release it yourself. Someone else → `stopped`.
- **Commit** without asking, naming every path. No ticket for this model → leave the key out. Never push, switch branches, or edit the optimizer tools (except `bestPossible` in `targets.json`), other models or tickets.
- **Doubt about a compare picture is a no.** A skipped model is better than a broken one.
- Interrupted and resumed → look at `git status`, the last commit and Unity first. "Before" photos from the first try stay valid; never take them again after a swap.

## Undo
Needed whenever you end without a commit. Only this model's files:
1. `ModelOptimizer.Undo(item)` in Unity. In a round 2, skip this: step 2 brings the first round back.
2. `git status --porcelain` for the scene and the model folders. Restore the tracked files this run changed with `git restore -- <paths>`, and delete the new files this run made, with their `.meta`. Never `git clean`, `git reset` or `git stash`.
3. Refresh, reopen the scene, no console errors. `git status` for those folders must be empty.

Keep `docs/optimization/<item>/`: the pictures show what went wrong.

## Result
End with one result. The runner reads it; in a normal chat, say it in a sentence.
| Status | When |
|---|---|
| `done` | Committed, tests ran, every compare picture looked at. Also a round 2 that only added the item to `bestPossible` |
| `skipped` | The model is the problem (doesn't look right after 3 rounds, or `STOP` from UseLight). Undone |
| `stopped` | The environment is the problem (Unity or Blender doesn't answer, Play mode, compile errors that aren't yours, a refused tool call, undo failed). The next model would fail too |

`before` and `after` are triangles per copy. `summary`: visible differences, what wasn't tested, or why it ended, in one or two plain sentences.
