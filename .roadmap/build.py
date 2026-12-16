"""Write lifepay-os-roadmap/index.html from the template and a Linear issue dump.

The dump comes from the Linear MCP connector (no API key):
  list_issues team="RUS" limit=250
    fields=["title","priority","startedAt","completedAt","dueDate","statusType","project","assignee"]
saved as {"issues": [...]} (pages combined). Run from the repo root:
  python3 .roadmap/build.py /path/to/issues.json
"""
import json
import os
import sys
from datetime import datetime, timezone

# The public page carries no people names; tasks covered by the shipped localization module are dropped.
COVERED = {"Evgeny Krasnokutsky"}


def name(v):
    if isinstance(v, dict):
        return v.get("name") or v.get("displayName")
    return v


def scalar(v, key):
    return v.get(key) if isinstance(v, dict) else v


issues = json.load(open(sys.argv[1], encoding="utf-8"))["issues"]
rows = []
for n in issues:
    if name(n.get("assignee")) in COVERED:
        continue
    r = {
        "id": n.get("identifier") or n["id"],
        "title": n["title"],
        "statusType": n.get("statusType") or scalar(n.get("state"), "type"),
        "project": name(n.get("project")),
        "startedAt": n.get("startedAt"),
        "completedAt": n.get("completedAt"),
        "dueDate": n.get("dueDate"),
        "priority": scalar(n.get("priority"), "value"),
    }
    rows.append({k: v for k, v in r.items() if v is not None})

if not rows:
    raise SystemExit("no issues; keeping the current page")

data = {"generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"), "issues": rows}
blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
html = open(".roadmap/template.html", encoding="utf-8").read()
assert html.count("/*DATA*/") == 1, "template placeholder missing"
os.makedirs("lifepay-os-roadmap", exist_ok=True)
open("lifepay-os-roadmap/index.html", "w", encoding="utf-8").write(html.replace("/*DATA*/", blob, 1))
print(f"{len(rows)} issues")
