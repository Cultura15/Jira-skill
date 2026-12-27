"""Writes docs/jira/ from a saved searchJiraIssuesUsingJql result (see .claude/skills/jira-sync/SKILL.md).

Usage: python3 -I tools/claude/jira_sync.py <page1.json[,page2.json…]> docs/jira [all]
`all` also deletes files of tickets that no longer exist; a partial fetch only rewrites its own tickets.
"""
import json, sys, os, subprocess
src, out = sys.argv[1], sys.argv[2]
full = len(sys.argv) > 3 and sys.argv[3] == "all"
def load(paths):
    # The connector returns issues as data.issues[], issues[] or issues.nodes[]; pages can be several files.
    found = []
    for path in paths.split(","):
        doc = json.load(open(path))
        doc = doc.get("data", doc)
        issues = doc["issues"]
        found += issues["nodes"] if isinstance(issues, dict) else issues
    return found
nodes = load(src)
os.makedirs(out, exist_ok=True)
def cell(s): return (s or "").replace("|", "\\|").replace("\n", " ")
def num(k): return int(k.split("-")[1])
by = {n["key"]: n for n in nodes}
children = {}
for n in nodes:
    p = (n["fields"].get("parent") or {}).get("key")
    children.setdefault(p, []).append(n)
html = []
written = 0
for n in nodes:
    f = n["fields"]; k = n["key"]
    typ = f["issuetype"]["name"]
    epic = (f.get("parent") or {}).get("key", "-")
    desc = f.get("description") or ""
    if desc.lstrip().startswith("<"): html.append(k)
    L = [f"# {k} · {f['summary']}", "",
         "| Status | Type | Epic | Labels | Priority | Updated |", "|---|---|---|---|---|---|",
         f"| {cell(f['status']['name'])} | {typ} | {epic} | {cell(', '.join(f.get('labels') or [])) or '-'} | {(f.get('priority') or {}).get('name','-')} | {f.get('updated','')[:16].replace('T',' ')} |",
         "", desc.strip(), "", "## Comments"]
    cs = (f.get("comment") or {}).get("comments") or []
    if not cs: L.append("_none_")
    for c in cs:
        L += ["", f"### {(c.get('author') or {}).get('displayName','?')} · {c.get('created','')[:16].replace('T',' ')}", (c.get("body") or "").strip()]
    if typ == "Epic":
        L += ["", "## Tickets", "| Key | Summary | Status |", "|---|---|---|"]
        for c in sorted(children.get(k, []), key=lambda x: num(x["key"])):
            L.append(f"| {c['key']} | {cell(c['fields']['summary'])} | {c['fields']['status']['name']} |")
    open(os.path.join(out, f"{k}.md"), "w").write("\n".join(L) + "\n"); written += 1
st = lambda n: n["fields"]["status"]["name"]
row = lambda n: f"| {n['key']} | {cell(n['fields']['summary'])} | {st(n)} |"
synced = subprocess.check_output(["date", "-u", "+%Y-%m-%d %H:%M UTC"]).decode().strip()
needs = [n for n in nodes if st(n) in ("Needs Owner", "In Review"@@if final@@, "@@FINAL_COLUMN@@"@@end@@)]
queue = [n for n in nodes if st(n) == "Ready for Claude" and n["fields"]["issuetype"]["name"] != "Epic"]
R = ["# @@PROJECT_KEY@@ local copy (read-only, from Jira)", "", f"Synced: {synced} · {len(nodes)} tickets · refresh with `/jira-sync`", "",
     f"## Needs you ({len(needs)})", "| Key | Summary | Status |", "|---|---|---|"] + [row(n) for n in needs] + ["",
     f"## Queue ({len(queue)})"] + (["| Key | Summary | Status |", "|---|---|---|"] + [row(n) for n in queue] if queue else ["_empty_"]) + ["", "## Epics"]
epics = [n for n in nodes if n["fields"]["issuetype"]["name"] == "Epic"]
groups = [(e["key"], e["fields"]["summary"]) for e in epics] + [(None, "No epic")]
for ek, name in groups:
    kids = sorted(children.get(ek, []), key=lambda x: num(x["key"]))
    if ek is None and not kids: continue
    opn = [c for c in kids if st(c) != "Done"]; done = len(kids) - len(opn)
    R += ["", f"### {ek + ' · ' if ek else ''}{name} (open {len(opn)} · done {done})"]
    R += (["| Key | Summary | Status |", "|---|---|---|"] + [row(c) for c in opn]) if opn else ["_no open tickets_"]
if full:
    open(os.path.join(out, "README.md"), "w").write("\n".join(R) + "\n"); written += 1
keys = {f"{n['key']}.md" for n in nodes} | {"README.md"}
removed = [f for f in os.listdir(out) if f not in keys] if full else []
for f in removed: os.remove(os.path.join(out, f))
print("written", written, "needs", len(needs), "queue", len(queue), "removed", removed, "html", html)
