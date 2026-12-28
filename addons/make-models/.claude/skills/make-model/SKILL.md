---
name: make-model
description: Make a new 3D model that is light from the start - pick its limits, generate it with Tripo or in Blender, clean it, check it, send the owner a picture to like or send back, put it in Unity, commit. Use for "/make-model a food cart", "generate a model", "make this with Tripo", "I have a new model", and "/make-model setup".
argument-hint: "[what it is | path to a .glb | setup]"
---

# /make-model

Input: **$ARGUMENTS**. The owner may not be a 3D artist: plain words, and click-by-click steps for anything they must do.
**Two goals, both count: it looks nice, and it is very light.** A limit is the most a model may have, never the target: take the lightest version that still looks the same.
The limits are in `tools/claude/models/limits.json` and nowhere else: `python3 tools/claude/models/check_model.py` lists them.
Run every command from the repo root. Below, `$M` is `docs/models/<name>` (local, gitignored), and `<blender>` is the Blender program (Mac: `/Applications/Blender.app/Contents/MacOS/Blender`).

| Input | Do |
|---|---|
| an idea, a ticket or a picture | Steps 1-8 |
| a `.glb` the owner already has | Steps 1, 2, then 4-8 |
| `setup` | "Setup" below |

Blender runs in the background (`-b`), so it needs no open window. One model at a time.
Every Tripo try costs credits: **no paid call without the owner's yes in this chat**, or a limit in an approved plan. Never buy credits or change the plan.

## Fresh context per model
More than one model, or a session that already did other work → each model gets a **new** `general-purpose` helper (never a `fork`), one after another. The session itself only coordinates, sends the pictures and passes on the owner's answers.
- **Its prompt:** the model's name, its ticket, "read `.claude/skills/make-model/SKILL.md` and do it for this model only", the step to start at, and the owner's words for an "again".
- **The lock:** the coordinator holds it. The helper never acquires, renames or releases it.
- **The model table** is the memory: one `🤖 Claude · Models` comment on the ticket (no ticket → `docs/models/README.md`), edited after every step, one row per model: name · state (generating, to judge, liked, again, in Unity) · Tripo task ids · tries · triangles · texture · credits · file · date and words of the owner's answer. Read its row before submitting: a task that is already there is looked up, not paid again.
- **It returns** at most 10 lines: state, numbers as the tools printed them, picture paths, credits before and after, open questions. The coordinator opens the picture and runs `check_model.py` again before anything goes to the owner.

## 1. Which kind
Pick the type from `limits.json`. `close_prop` is for things only seen from nearby: one version, no far-away ones. Between two types → the lighter one. Look first whether the project already has a model that fits.

## 2. Agree on it
In this order: reuse one that is there → make it by code or in Blender (rings, signs, simple shapes) → generate it.
Show: type, real height in metres, copies, triangles close up x copies, materials, texture size, the prompt or picture, and the credits for at most 2 tries. Doesn't fit → fewer copies or a smaller type, not a higher limit. Then wait for the yes, unless an approved plan already gives it.

## 3. Generate with Tripo
Through the `tripo` MCP server. Not connected → "Setup", and stop. The tools' own descriptions win over this file: names change.
- **Who makes it:** simple shapes with straight or round parts → Claude, in Blender with a script, no credits. Organic shapes, characters and animals → Tripo.
- Use the low-poly family (Smart Mesh P1), not HD: it makes hundreds of thousands of triangles that then have to go again.
- Face limit = the model's own triangles, or its type's. Texture 2K, **no PBR**: one colour texture, no normal, metal or roughness maps. Private, if the tool asks.
- A picture gives better control than text: one object, plain background, seen from the front and a little from above.
- Prompt style: `<object>. Stylized low poly game asset, smooth rounded shapes, flat bright clean colours, matte, single object, centered, no ground, no text, no tiny loose parts.` Add signs and logos in Unity, never generate them.
- Write the task id into the model table right after submitting. After an error look the task up first: submitting again can cost twice.
- Export and download at once, links are short-lived: props as GLB to `$M/raw.glb`, characters as FBX with the texture inside. Blender can't open the GLB → export again as FBX and convert.
- **One family:** the first model the owner likes sets the style. Use its picture or repeat its words: same proportions, same roundness, same few colours.
- **What makes a light model look nice:** a strong outline that reads from far away, big shapes instead of many small ones, rounded edges, detail and soft shadow painted into the texture, one clear accent colour. No thin sticks, loose bits, noise or dirt.
- Wrong shape → change the prompt, one more try. Still wrong → stop and show the owner. Never a third paid try on your own.
- **Characters and animals:** also rig them. Skip `prepare_model.py`, it would break the skeleton.

## 4. Clean and reduce
```bash
<blender> -b --factory-startup -P tools/claude/models/prepare_model.py -- $M/raw.glb <type> <height> $M/ready <name> [triangles] [texture]
```
It joins the parts, sets the real size, puts it on the ground, shrinks the texture, reduces what is over, and writes the close-up and far-away versions.
Then look for the lightest one that still looks the same: make it again under other names, for example with 60% and 35% of the triangles and half the texture, and put them under each other:
```bash
<blender> -b --factory-startup -P tools/claude/models/show.py -- $M/versions.jpg $M/ready/<name>.glb $M/ready/<name>_60.glb $M/ready/<name>_35.glb
```
Choose the lightest without a changed outline, dents, flat round parts or a smeared texture. Unsure between two → the nicer one, if it is within the limit. Make the chosen one once more under the plain `<name>`.

## 5. Check
```bash
python3 tools/claude/models/check_model.py <type> $M/ready/<name>.glb $M/ready/<name>_far1.fbx $M/ready/<name>_far2.fbx
```
As many far versions as `prepare_model.py` wrote. A model with its own lower number: add `--triangles <number>` at the end.
`OK` → go on. `OVER` → fix it, at most 3 rounds. `CAN'T CHECK` is not a pass. A character is an `.fbx`: its texture size can't be read there, look at the picture file itself.

## 6. Ask the owner: like or again
**Nothing goes into `Assets/` before their "like".**
1. `<blender> -b --factory-startup -P tools/claude/models/show.py -- $M/show.jpg <file>[@height] …`: one row per model, next to a 1.7 m person. Look at it yourself first: never send a model that is broken, or that you would not call nice.
2. Send it with SendUserFile when that tool exists, else give the full path. Props in groups of up to 4, characters one by one. Caption: name, triangles, credits used, and "Like, or again with what to change?" A helper returns the path instead, and the coordinator sends it.
3. Don't wait: go on with the next model, or with the ticket and a stand-in. "Like" without a name means the last group.
4. **like** → write it in the model table with the date, then step 7. **again** → change the prompt with their words and generate once more; that try is paid by their answer. After 3 "again" suggest another way: a picture as the start, a simpler shape, or Blender.

## 7. Into Unity
1. `tools/claude/lock.sh status` first, unless a coordinator holds the lock. Unity in Play mode → wait.
2. `ready/<name>.glb` and the far versions → `<modelFolder from limits.json>/<name>/`. A `.glb` needs a glTF importer in the project; without one use `ready/<name>.fbx` and its texture.
3. Far versions → one prefab with an `LODGroup`. Simple box colliders only. No own shadow for small props.
4. Look at it in the scene, at its real size and light, and send that picture too. Unity closed → "not checked in the scene".

## 8. Commit and report
`/verify`, then one commit with this model's files and their `.meta`: `feat(models): <model>, <n> triangles [<ticket>]`. Push only when the owner asks.
In chat: a picture, the numbers next to the limits, what it cost, what wasn't tested. Never claim a frame rate from triangle counts.

## Setup
1. **Limits:** ask which folder new models go to and write it to `modelFolder` in `limits.json`. The limits are starting values: only the owner changes them.
2. **Blender** is installed: `<blender> --version`.
3. **Tripo**, only for generated models. A paid Tripo Studio plan; read Tripo's terms on who owns models from a free plan.
   - `claude mcp add --transport http --scope local tripo https://msapi.tripo3d.ai/mcp`
   - The owner signs in themselves: `claude mcp login tripo`, in a terminal in the project folder.
   - New session. `claude mcp list` shows `tripo` connected. Test with a read-only call: list two recent models.

Never put a Tripo key in the repo, a ticket or the chat. Tripo's own notes: https://github.com/Tripo-Developer/Tripo-Studio-MCP
