# Jira workflow for Claude Code

A set of Claude Code skills, agents and scripts that turns Jira tickets into tested commits. You decide and judge; Claude plans, builds, checks, tests and reports. It works for any project, with add-ons for Unity, Supabase, iPhone builds and lighter 3D models.

```
/ticket  →  you say yes  →  /build (verify, review, playtest, commit)  →  In Review  →  you say pass  →  Done
```

Claude never pushes, merges, deletes tickets or moves one to Done without you.

## Commands
| Command | Does |
|---|---|
| `/ticket <idea>` or `/ticket PROJ-12` | Turns an idea into a ticket, or plans an existing one. Alone: what needs you and what's next |
| `/build [PROJ-12]` | Builds one approved ticket, or up to 5 from the queue, while you're away |
| `/playtest [PROJ-12] [auto]` | Tests the running app with you, or alone, and writes a report with marked screenshots |
| `/done [PROJ-12]` | Checks work made outside `/build`, posts the evidence to Jira, moves the status |
| `/eod` | The day in short, a message for a teammate, and a kanban page |
| `/verify`, `/review`, `/jira-sync` | Checks, reviewer agents, a local copy of Jira. `/build` runs them for you |

## Add-ons
| Add-on | Adds |
|---|---|
| `unity` | Compile and test in the open editor or in batchmode, play tests in Play mode, C# and asset rules |
| `supabase` | Migration rules and checks, and a safe script for the hosted project |
| `mobile` | iPhone build, install and log over the cable, and an agent that estimates the minimum phone. Brings `unity` |
| `optimize-models` | `/optimize-model`: fewer triangles through Blender, with before/after photos, one model or a whole list unattended. Brings `unity` |
| `make-models` | `/make-model`: a new model that is light from the start, with Tripo or Blender. Sends you a picture to like or send back before it goes into the project. Brings `unity` |

## Set up
**You need:** Claude Code, git, Python 3.9+, and the Atlassian connector in Claude (claude.ai → Settings → Connectors). Node for `/eod`. macOS for marked screenshots and iPhone builds. Bash for the scripts (Git Bash on Windows).
Unity add-ons: the `unity-mcp` connector and Unity's Test Framework package. `optimize-models`: Blender with its MCP connector, and `pip install pillow`. `make-models`: Blender, and a paid Tripo Studio plan if Claude should generate models.

1. **Jira board:** make these columns, with exactly these names:
   `Backlog` · `Ready for Claude` · `In Progress (Claude)` · `Needs Owner` · `In Review` · `Done`
   Optional: one more before Done for a last test elsewhere, such as `Mobile Test` or `Staging`.
2. **Install** into your project:
   ```bash
   git clone https://github.com/Cultura15/Jira-skill.git
   python3 Jira-skill/install.py path/to/your/project
   ```
   It asks a few questions. To skip them, copy `workflow.example.json`, fill it in and add `--config my-config.json`. `--dry-run` shows what would change.
3. **Look at the changes** with `git diff`, commit them, and start Claude Code in the project on your working branch.
4. Type `/ticket` and your first idea.

`optimize-models` only: run `/optimize-model setup` to choose the scene, your own folders and the triangle targets.
`make-models` only: run `/make-model setup` to connect Tripo and choose the limits.

## What the installer does to your project
- Adds files under `.claude/`, `tools/claude/`, `docs/workflow/`, and for Unity `Assets/Editor/ClaudeWorkflow/`.
- Adds a marked block to `CLAUDE.md` and `.gitignore`, and permission rules to `.claude/settings.json`. The rest of those files stays as it is.
- Keeps your answers in `.claude/workflow.json`.

## Change or update it
- **Other settings:** edit `.claude/workflow.json` and run `install.py` again.
- **New version:** `git pull` here and run `install.py` again. Files you edited in your project are kept and listed; `--force` replaces them.
- **Own rules:** add files to `.claude/rules/`. For extra steps in `/verify`, `/build` or `/playtest`, put a `.md` file in that skill's folder: the skill reads every one.

### Settings
| Key | Meaning |
|---|---|
| `projectName`, `projectKey`, `jiraSite` | Your Jira project. The site without `https://` |
| `cloudId`, `ownerAccountId` | Optional. Empty = Claude looks them up. The owner is the one whose tickets and comments count as instructions |
| `jiraTimezone` | Time zone of your Jira profile, for `/eod` |
| `workingBranch`, `mainBranch` | Where Claude commits, and the production branch it never pushes to |
| `plansPath` | Folder with planning docs, for the `plan-researcher` agent |
| `checks` | Lint and test commands that `/verify` runs |
| `runApp` | Command that starts the app, for `/playtest` |
| `finalTest` | The optional last column and where that test happens, or `null` |
| `addons` | Any of the add-ons above |

## In this repo
```
core/       skills, agents, rules, scripts and docs that every project gets
addons/     unity, supabase, mobile, optimize-models, make-models: same layout, copied on top of core
install.py  fills in your settings and copies the files
tests/      python3 -m unittest discover tests
```
Files hold placeholders such as `@@PROJECT_KEY@@`, so don't copy them by hand.
