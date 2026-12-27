#!/usr/bin/env python3
"""Optimize several models unattended: one new Claude process, so one fresh context, per model.

  python tools/claude/models/auto.py Bench Lamp         run these, in this order
  python tools/claude/models/auto.py --dry-run Bench    check everything, start nothing
  python tools/claude/models/auto.py --stop             finish the current model, then stop

Started by /optimize-model auto. Each process runs /optimize-one <model>.
Results: docs/optimization/auto/<start time>.md. Raw logs: Logs/optimize/.
"""
import argparse
import ctypes
import json
import os
import re
import subprocess
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TARGETS = Path(__file__).with_name("targets.json")
RESULTS = ROOT / "docs/optimization/auto"
LOGS = ROOT / "Logs/optimize"
STOP_FILE = RESULTS / "STOP"

RETRY_MINUTES = 15
MAX_WAIT_HOURS = 12
LIMIT_TEXT = re.compile(r"hit your .*limit|usage limit|rate limit|overloaded", re.I)
RESULT_SCHEMA = {
    "type": "object",
    "properties": {
        "status": {"enum": ["done", "skipped", "stopped"]},
        "before": {"type": "integer"},
        "after": {"type": "integer"},
        "summary": {"type": "string"},
    },
    "required": ["status", "summary"],
}


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()


def git_bash():
    # On Windows a plain "bash" can be WSL, which sees other paths.
    if sys.platform != "win32":
        return "bash"
    return str(Path(git("--exec-path")).parents[3] / "bin/bash.exe")


def lock(action, name):
    return subprocess.run([git_bash(), "tools/claude/lock.sh", action, name], cwd=ROOT).returncode


def keep_awake():
    if sys.platform == "win32":
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
    elif sys.platform == "darwin":
        subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])


def changed_assets():
    config = json.loads(TARGETS.read_text(encoding="utf-8"))
    return git("status", "--porcelain", "--", config["scene"], config["lightFolder"], *config["ownedFolders"])


def refuse_reason(models):
    if git("branch", "--show-current") in ("", "@@MAIN_BRANCH@@"):
        return "on @@MAIN_BRANCH@@ or on no branch"
    if changed_assets():
        return "uncommitted changes in the scene or the model folders"
    known = [target["name"] for target in json.loads(TARGETS.read_text(encoding="utf-8"))["targets"]]
    for model in models:
        if model not in known:
            return f"{model} is not in targets.json"
    return None


def ask_claude(args, prompt, session, resume, log):
    command = ["claude", "-p", prompt, "--resume" if resume else "--session-id", session,
               "--permission-mode", "auto", "--model", args.model, "--max-budget-usd", str(args.budget),
               "--output-format", "json", "--json-schema", json.dumps(RESULT_SCHEMA)]
    try:
        run = subprocess.run(command, cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True,
                             text=True, encoding="utf-8", errors="replace", timeout=args.minutes * 60)
    except subprocess.TimeoutExpired:
        return {"error": f"no result after {args.minutes} minutes"}
    with log.open("a", encoding="utf-8") as file:
        file.write(run.stdout + run.stderr + "\n")
    try:
        reply = json.loads(run.stdout)
    except json.JSONDecodeError:
        reply = {"is_error": True, "result": (run.stderr or run.stdout).strip()[-300:]}
    if not reply.get("is_error") and reply.get("structured_output"):
        return reply["structured_output"]
    text = str(reply.get("result") or reply.get("subtype") or "no result")
    status = reply.get("api_error_status") or 0
    return {"error": text, "retry": status == 429 or status >= 500 or bool(LIMIT_TEXT.search(text))}


def optimize(model, args, log):
    """Waits out usage limits and resumes the same session, so a half-finished model is continued."""
    session, prompt, resume = str(uuid.uuid4()), f"/optimize-one {model}", False
    give_up = time.time() + MAX_WAIT_HOURS * 3600
    while True:
        result = ask_claude(args, prompt, session, resume, log)
        if not result.get("retry") or time.time() > give_up:
            return result
        print(f"  usage limit or server problem, trying again in {RETRY_MINUTES} min: {result['error'][:120]}", flush=True)
        time.sleep(RETRY_MINUTES * 60)
        prompt, resume = "You were interrupted. Check the state of git, Unity and Blender, then finish this model.", True


def run_model(model, args, log):
    """Returns (status, before, after, note). 'stopped' ends the whole run."""
    name = model.replace("_", "-")  # lock.sh accepts no underscore
    if lock("wait", name) != 0:
        return "stopped", None, None, "the build lock is stale: see tools/claude/lock.sh status"
    head, branch = git("rev-parse", "HEAD"), git("branch", "--show-current")
    try:
        result = optimize(model, args, log)
    finally:
        lock("release", name)

    status, note = result.get("status", "failed"), result.get("summary") or result.get("error", "")
    committed = git("rev-parse", "HEAD") != head
    if git("branch", "--show-current") != branch:
        return "stopped", None, None, "the branch changed during the run. " + note
    if changed_assets():
        return "stopped", None, None, "left uncommitted files in the scene or the model folders, look at them first. " + note
    if status == "done" and not committed:
        status, note = "failed", "said done, but made no commit. " + note
    elif status != "done" and committed:
        status, note = "stopped", "made a commit but did not finish. " + note
    return status, result.get("before"), result.get("after"), note


def write_report(path, rows, waiting, ending):
    lines = [f"# Unattended model run, {path.stem}", "", ending, "",
             "| Model | Result | Before | After | Commit | Minutes | Note |", "|---|---|---|---|---|---|---|"]
    lines += ["| " + " | ".join(str("" if cell is None else cell).replace("|", "/").replace("\n", " ") for cell in row) + " |" for row in rows]
    if waiting:
        lines += ["", "Not started: " + ", ".join(waiting)]
    lines += ["", "Nothing is pushed. Each model still needs your look and a \"pass\". Frame rate was not measured."]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("models", nargs="*")
    parser.add_argument("--model", default="opus", help="Claude model (default opus: it has to judge photos)")
    parser.add_argument("--budget", type=float, default=25, help="most USD per model")
    parser.add_argument("--minutes", type=int, default=120, help="most minutes per model")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--stop", action="store_true")
    args = parser.parse_args()

    RESULTS.mkdir(parents=True, exist_ok=True)
    if args.stop:
        STOP_FILE.touch()
        print("Will stop after the current model.")
        return 0
    models = list(dict.fromkeys(args.models))
    if not models:
        parser.error("name at least one model")
    reason = refuse_reason(models)
    if reason:
        print("Not started: " + reason, file=sys.stderr)
        return 1
    if args.dry_run:
        print("Would run, one fresh Claude each: " + ", ".join(models))
        return 0

    STOP_FILE.unlink(missing_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    keep_awake()
    report = RESULTS / f"{datetime.now():%Y-%m-%d_%H%M}.md"
    rows, failures, ending = [], 0, "Finished the list."
    for index, model in enumerate(models):
        if STOP_FILE.exists():
            STOP_FILE.unlink()
            ending = "Stopped on request."
            write_report(report, rows, models[index:], ending)
            break
        write_report(report, rows, models[index + 1:], f"Running: {model}")
        print(f"[{index + 1}/{len(models)}] {model}", flush=True)
        started = time.time()
        status, before, after, note = run_model(model, args, LOGS / f"{report.stem}_{model}.log")
        commit = git("rev-parse", "--short", "HEAD") if status == "done" else ""
        rows.append([model, status, before, after, commit, round((time.time() - started) / 60), note])
        print(f"  {status}: {note}", flush=True)
        failures = failures + 1 if status == "failed" else 0
        if status == "stopped" or failures == 2:
            ending = f"Stopped early at {model}: " + ("two failures in a row." if failures == 2 else "needs you.")
            write_report(report, rows, models[index + 1:], ending)
            break
    else:
        write_report(report, rows, [], ending)
    print(f"{ending} Report: {report.relative_to(ROOT).as_posix()}")
    return 0 if ending == "Finished the list." else 1


if __name__ == "__main__":
    sys.exit(main())
