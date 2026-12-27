# Triangle targets

The numbers live in `tools/claude/models/targets.json`; `ModelOptimizer.Inventory()` shows each model against them. They are starting numbers, not measured limits: a phone test may change them.

| Key | Value |
|---|---|
| `scene` | The scene that is measured and photographed |
| `lightFolder` | Where the light models and meshes go |
| `ownedFolders` | Folders with prefabs we may change |
| `unlistedFrom` | From how many triangles in the scene a model is named under `NOT ON THE LIST` |
| `targets` | `name` (letters, digits, dashes), `sources` (file names of the prefabs or models, without extension), `kind` (free text), `triangles` for one copy |
| `bestPossible` | Items still above target, but lighter looks wrong |

## `/optimize-model setup`
1. Ask for the scene and which folders are the team's own. Write them to `targets.json`.
2. Run `Inventory()`. Suggest a target for each heavy model on the `NOT ON THE LIST` line, from the table below, and add them after the owner's yes.

| Kind | Starting target, close up |
|---|---|
| Simple prop | 4,000 |
| Detailed prop | 10,000 |
| Building | 15,000 |
| Largest one-off building | 20,000 |
| Cloud, tree, flower, lamp with many copies | 150-1,500 |

**Close to target, not at any price.** Slightly more angular up close is fine. Stop at the best good-looking version.

## Round 2 (status `round 2`: has a light version, still above target)
1. Start from the original model again, not from the light one, with a larger `tol_cm`. Read `docs/optimization/<item>/README.md` first: it says which parts broke and at which limit.
2. The "before" photos of the original stay. Don't take them again.
3. Export over the same light file and run `UseLight` again.
4. Best good-looking version is still above target → add the item to `bestPossible`, in the same commit.
