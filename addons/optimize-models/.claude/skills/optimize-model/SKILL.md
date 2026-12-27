---
name: optimize-model
description: Make one of our 3D models lighter for phones, from start to finish - measure, reduce in Blender, swap in Unity, before/after photos, report and commit. Use for "/optimize-model", "/optimize-model Bench", "make this model lighter", "which model is next", and for "/optimize-model auto", "optimize the models while I'm away".
argument-hint: "[model | next | auto [n | models] | list | setup]"
---

# /optimize-model

Scope: **$ARGUMENTS**. Explain in plain words: the owner may not be a 3D artist. Give click-by-click steps for anything they must do.
Goal: far fewer triangles while the model looks the same from where people see it. Missing parts, holes or a changed outline are never fine.
How light is light enough: [targets.md](targets.md). Read it before working on any model.

| Call | Do |
|---|---|
| a model | That one model, steps 1-7 |
| `next` | The heaviest `to do` or `round 2` in `list` |
| `auto`, `auto 5`, `auto Bench Lamp` | Several models without the owner, each in a fresh context: see "Auto" below. Do not do steps 1-7 in this session |
| `list` or nothing | Show `ModelOptimizer.Inventory()` as a table, heaviest first, with its `NOT ON THE LIST` and `SCENE` lines. Say which is next. Change nothing |
| `setup` | Fill in `tools/claude/models/targets.json` with the owner: see [targets.md](targets.md) |

One model per session. Naming a model is the owner's go-ahead for that model only; `auto` is the go-ahead for the models it lists.

## Auto
This session only starts the run and reports. `tools/claude/models/auto.py` opens a new Claude process per model, which runs [/optimize-one](../optimize-one/SKILL.md) and ends.
1. Unity and Blender answer over MCP, the scene from `targets.json` is open, saved, and not in Play mode. Otherwise say what to open, and stop.
2. Models: the ones named, else the `AUTO ORDER` line of `Inventory()`. A number = only the first n.
3. `python3 tools/claude/models/auto.py --dry-run <models>`. It refuses on `@@MAIN_BRANCH@@`, with uncommitted scene or model changes, or for an unknown model: tell the owner why.
4. Same command without `--dry-run`, with `run_in_background`. Tell the owner the list, and: keep the computer on and this app open, don't touch Unity or Blender. Don't poll.
5. When it ends, read the newest `docs/optimization/auto/*.md`. Report the table, what was skipped and why, and for each finished model 2 compare pictures and test steps. Look at the pictures first: no pass without the owner.

- Stop after the current model: `python3 tools/claude/models/auto.py --stop`.
- A usage limit → it waits and continues the same model. A model that can't be made to look right → undone, on to the next. Half-done files, a tool that stopped answering, or two failures in a row → the run stops.

## Our own models only
Allowed: what `targets.json` lists. A prefab in `ownedFolders` is changed itself. Anything else, such as an asset-store model, only gets a light mesh on its copies in the scene: its own files stay untouched. Not sure → ask.

## 1. Prepare
1. Blender and Unity both answer over MCP; Unity has the scene open, saved, not in Play mode. Otherwise tell the owner what to open, and stop.
2. Stay on the current branch, never `@@MAIN_BRANCH@@`. Don't switch branches while Unity is open.
3. `tools/claude/lock.sh acquire <ticket or model>` (letters, digits and dashes only); release it at the end, also after a failure.
4. Look for uncommitted changes in the scene and the model folders. Someone else's → stop and ask.

## 2. Before
In Unity (`Unity_RunCommand`, `using ClaudeWorkflow;`): `ModelOptimizer.Measure(item)`, then `ModelOptimizer.Shoot(item, "before")`. Do this before any change: the "before" photos can't be taken later. `Measure` also prints each mesh's file: that model file is the `source` below.

## 3. Reduce in Blender
```python
R = "<repo path with forward slashes>/"
ns = {}; exec(open(R + "tools/claude/models/optimize_model.py").read(), ns)
result = ns["optimize"](source=R + "<model file>", out_fbx=R + "<lightFolder>/<name>.fbx", scale=<size in the scene / size in the file>, tol_cm=1,
                        keep_parts=True, remove_hidden=False, blend_copy=R + "docs/optimization/<name>/<name>.blend")
```
- `tol_cm` is how far the surface may move in the scene: about 0.6 for things people stand next to, 1-1.5 for buildings, 3-5 for things far away. `detail={"Sign": .4}` sets it per part (text, logos, faces).
- `keep_parts=True` always: Unity finds the parts by name. (`palette_dir` merges parts into one material and needs your own import step in Unity.)
- `remove_hidden=True` also drops faces no camera outside can see. Only for closed props nobody can go inside.
- `warnings` not empty → solve it before going on.
- Blender's own scenes stay untouched; each model gets a scene `OPT_<name>`.

## 4. Swap in Unity
1. Refresh, wait for the import, no console errors.
2. `ModelOptimizer.UseLight(item, "<model file>", "<lightFolder>/<name>.fbx")`. `OK` → go on. `PARTLY` → the listed parts kept their heavy mesh: fix it or say so. `STOP` → nothing was swapped: find out why.
3. `Measure(item)`, `Shoot(item, "after")`.

Only meshes are swapped, so colliders, positions, materials and hand-made scene changes stay. Never delete the original. Skinned meshes aren't touched.

## 5. Compare
`python3 tools/claude/evidence/compare.py docs/optimization/<item in lower case> --before "<n> triangles" --after "<n> triangles"` (needs Pillow)

**Look at every `compare_*.jpg` yourself.** The percentages miss things. Check for missing parts, holes, dark or shiny patches, a changed outline, wrong colours. `size=` before and after must agree to about 2 x `tol_cm`.
Bad → lower `tol_cm` for that part and go back to step 3, at most 3 rounds. Still bad → `ModelOptimizer.Undo(item)`, delete the light model, and report what you saw.

## 6. Check and commit
1. `/verify`. Failures that were there before: name them, don't hide them.
2. Report `docs/optimization/<item>/README.md` (local, gitignored): before/after table (triangles, vertices, mesh KB, copies, total in the scene), what changed, visible differences, what wasn't tested.
3. Commit only this model's files, each with its `.meta`: `perf(models): lighter <model>, <n> to <n> triangles [<ticket>]`. Push only when the owner asks.

## 7. Hand over
A ticket was named → comment and status as in [../ticket/jira.md](../ticket/jira.md). In chat: the table, 2 compare pictures, what looks different, and test steps for the owner.
Frame rate is **not measured** until someone runs it on a phone. Never claim a frame rate from triangle counts.
