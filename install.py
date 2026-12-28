#!/usr/bin/env python3
"""Installs or updates the Jira workflow for Claude Code in a project. Needs Python 3.9+, no packages.

  python3 install.py <project folder>                          asks a few questions the first time
  python3 install.py <project folder> --config my-config.json  no questions
  python3 install.py <project folder> --dry-run                shows what would change

The answers are kept in <project>/.claude/workflow.json. Edit that file and run this again to change them.
Files you changed yourself are never overwritten, unless you add --force.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ADDONS = {"unity": [], "supabase": [], "mobile": ["unity"], "optimize-models": ["unity"], "make-models": ["unity"]}
CONFIG = ".claude/workflow.json"
HASHES = ".claude/workflow-files.json"
MERGED = {"gitignore.block", "CLAUDE.block.md", ".claude/settings.json"}
DEFAULTS = {
    "cloudId": "", "ownerAccountId": "", "jiraTimezone": "UTC", "workingBranch": "develop", "mainBranch": "main",
    "plansPath": "docs/", "checks": [], "runApp": "", "finalTest": None, "addons": [],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", type=Path)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true", help="also overwrite files you changed")
    args = parser.parse_args()
    if not args.project.is_dir():
        parser.error(f"no such folder: {args.project}")

    saved = args.project / CONFIG
    if args.config or saved.exists():
        config = json.loads((args.config or saved).read_text(encoding="utf-8"))
    else:
        config = ask()
    config = check({**DEFAULTS, **config})

    written, kept = install(args.project, config, args.dry_run, args.force)
    print(("Would write" if args.dry_run else "Written") + f": {len(written)} files")
    for path in written:
        print("  " + path)
    if kept:
        print("Kept, because they were changed or were there before (--force overwrites them):")
        for path in kept:
            print("  " + path)


def ask():
    def question(text, default=""):
        answer = input(f"{text}{f' [{default}]' if default else ''}: ").strip()
        return answer or default

    config = {
        "projectName": question("Project name"),
        "projectKey": question("Jira project key, e.g. PROJ").upper(),
        "jiraSite": question("Jira site, e.g. your-team.atlassian.net"),
        "jiraTimezone": question("Time zone of your Jira profile", "UTC"),
        "workingBranch": question("Branch that Claude commits to", "develop"),
        "mainBranch": question("Production branch", "main"),
        "checks": [c.strip() for c in question("Check commands (lint, tests), separated by ;").split(";") if c.strip()],
        "runApp": question("Command that starts the app"),
        "addons": question(f"Add-ons, separated by spaces ({', '.join(ADDONS)})").split(),
    }
    column = question("Extra Jira column for a final test, e.g. Mobile Test or Staging (empty = none)")
    if column:
        config["finalTest"] = {"column": column, "where": question("Where that test happens", "the phone")}
    return config


def check(config):
    problems = []
    if not config.get("projectName"):
        problems.append("projectName is missing")
    if not re.fullmatch(r"[A-Z][A-Z0-9_]+", config.get("projectKey", "")):
        problems.append("projectKey must look like PROJ")
    if not re.fullmatch(r"[A-Za-z0-9.-]+", config.get("jiraSite", "")):
        problems.append("jiraSite must be a host name, without https://")
    for key in ("workingBranch", "mainBranch"):
        if not re.fullmatch(r"[A-Za-z0-9._/-]+", config[key]):
            problems.append(f"{key} is not a branch name")
    if config["workingBranch"] == config["mainBranch"]:
        problems.append("workingBranch and mainBranch must differ: Claude never commits to production")
    if config["finalTest"] and not (config["finalTest"].get("column") and config["finalTest"].get("where")):
        problems.append("finalTest needs column and where")
    unknown = [a for a in config["addons"] if a not in ADDONS]
    if unknown:
        problems.append(f"unknown add-ons: {', '.join(unknown)}. Choose from: {', '.join(ADDONS)}")
    if problems:
        sys.exit("install: " + "\n         ".join(problems))

    needed = [n for a in config["addons"] for n in ADDONS[a]]
    config["addons"] = [a for a in ADDONS if a in config["addons"] or a in needed]
    if "mobile" in config["addons"] and not config["finalTest"]:
        config["finalTest"] = {"column": "Mobile Test", "where": "the phone"}
    return config


def install(project, config, dry_run=False, force=False):
    """Returns the paths written and the paths kept."""
    hashes_path = project / HASHES
    hashes = json.loads(hashes_path.read_text(encoding="utf-8")) if hashes_path.exists() else {}
    written, kept = [], []

    def write(name, data):
        path = project / name
        if path.exists() and path.read_bytes() == data:
            return
        written.append(name)
        if not dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

    parts = [HERE / "core", *(HERE / "addons" / a for a in config["addons"])]
    for part in parts:
        for source in sorted(p for p in part.rglob("*") if p.is_file()):
            name = source.relative_to(part).as_posix()
            if name in MERGED or "__pycache__" in name or name.endswith(".DS_Store"):
                continue
            data = render(source.read_text(encoding="utf-8"), config).encode()
            target = project / name
            if target.exists() and not force:
                current = digest(target.read_bytes())
                if current != digest(data) and current != hashes.get(name):
                    kept.append(name)
                    continue
            write(name, data)
            hashes[name] = digest(data)
            if source.suffix == ".sh" and not dry_run:
                target.chmod(0o755)

    write(".claude/settings.json", merged_settings(project, parts, config))
    ignored = "".join((p / "gitignore.block").read_text(encoding="utf-8") for p in parts if (p / "gitignore.block").exists())
    write(".gitignore", with_block(project / ".gitignore", ignored, "# jira-workflow start", "# jira-workflow end"))
    block = render((HERE / "core/CLAUDE.block.md").read_text(encoding="utf-8"), config)
    write("CLAUDE.md", with_block(project / "CLAUDE.md", block, "<!-- jira-workflow start -->", "<!-- jira-workflow end -->"))
    write(CONFIG, as_json(config))
    write(HASHES, as_json(dict(sorted(hashes.items()))))
    return written, kept


def render(text, config):
    """Fills in @@NAME@@, and keeps or drops @@if final@@ … @@end@@ and @@if !final@@ … @@end@@."""
    final = config["finalTest"] or {}
    text = re.sub(r"@@if (!?)final@@(.*?)@@end@@", lambda m: m[2] if bool(final) != bool(m[1]) else "", text, flags=re.S)
    values = {
        "PROJECT_NAME": config["projectName"], "PROJECT_KEY": config["projectKey"], "JIRA_SITE": config["jiraSite"],
        "CLOUD_ID": config["cloudId"] or "not set", "OWNER_ID": config["ownerAccountId"] or "not set",
        "JIRA_TZ": config["jiraTimezone"], "WORKING_BRANCH": config["workingBranch"], "MAIN_BRANCH": config["mainBranch"],
        "PLANS_PATH": config["plansPath"], "FINAL_COLUMN": final.get("column", ""), "FINAL_WHERE": final.get("where", ""),
        "COLUMN_COUNT": "7" if final else "6",
        "CHECKS": "\n".join(f"- `{c}`" for c in config["checks"]) or "None set here: use the add-ons below, and the commands that `CLAUDE.md` or the README name.",
        "RUN_APP": f"`{config['runApp']}`" if config["runApp"] else "the way `CLAUDE.md`, the README or an add-on says.",
    }
    return re.sub(r"@@([A-Z_]+)@@", lambda m: values[m[1]], text)


def merged_settings(project, parts, config):
    """Adds the permission rules to the project's own settings. Nothing is removed."""
    path = project / ".claude/settings.json"
    settings = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for part in parts:
        source = part / ".claude/settings.json"
        if not source.exists():
            continue
        ours = json.loads(render(source.read_text(encoding="utf-8"), config))
        if "$schema" in ours:
            settings.setdefault("$schema", ours["$schema"])
        for kind, rules in ours["permissions"].items():
            current = settings.setdefault("permissions", {}).setdefault(kind, [])
            current += [rule for rule in rules if rule not in current]
    return as_json(settings)


def with_block(path, block, start, end):
    """Replaces our block in a file that belongs to the project, or adds it at the end."""
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    ours = f"{start}\n{block.strip()}\n{end}\n"
    if start in text and end in text:
        before, rest = text.split(start, 1)
        return (before + ours + rest.split(end, 1)[1].removeprefix("\n")).encode()
    return ((text.rstrip("\n") + "\n\n" if text.strip() else "") + ours).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def as_json(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


if __name__ == "__main__":
    main()
