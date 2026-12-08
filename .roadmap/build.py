"""Fetch Linear team RUS issues and write lifepay-os-roadmap/index.html from the template.

Run from the repo root: LINEAR_API_KEY=... python3 .roadmap/build.py
"""
import json
import os
import urllib.request
from datetime import datetime, timezone

TEAM = "RUS"
# The public page carries no people names; tasks covered by the shipped localization module are dropped.
COVERED = {"Evgeny Krasnokutsky"}
QUERY = """
query($team: String!, $after: String) {
  issues(first: 100, after: $after, filter: {team: {key: {eq: $team}}}) {
    pageInfo { hasNextPage endCursor }
    nodes {
      identifier title priority startedAt completedAt dueDate
      state { type } project { name } assignee { name displayName }
    }
  }
}"""


def fetch():
    key = os.environ["LINEAR_API_KEY"]
    after, out = None, []
    while True:
        body = json.dumps({"query": QUERY, "variables": {"team": TEAM, "after": after}}).encode()
        req = urllib.request.Request(
            "https://api.linear.app/graphql",
            data=body,
            headers={"Content-Type": "application/json", "Authorization": key},
        )
        data = json.load(urllib.request.urlopen(req, timeout=60))
        if data.get("errors"):
            raise SystemExit(f"Linear error: {data['errors']}")
        page = data["data"]["issues"]
        out += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            return out
        after = page["pageInfo"]["endCursor"]


rows = []
for n in fetch():
    a = n.get("assignee") or {}
    if a.get("name") in COVERED or a.get("displayName") in COVERED:
        continue
    r = {
        "id": n["identifier"],
        "title": n["title"],
        "statusType": (n.get("state") or {}).get("type"),
        "project": (n.get("project") or {}).get("name"),
        "startedAt": n.get("startedAt"),
        "completedAt": n.get("completedAt"),
        "dueDate": n.get("dueDate"),
        "priority": n.get("priority"),
    }
    rows.append({k: v for k, v in r.items() if v is not None})

if not rows:
    raise SystemExit("no issues returned; keeping the current page")

data = {"generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"), "issues": rows}
blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
html = open(".roadmap/template.html", encoding="utf-8").read()
assert html.count("/*DATA*/") == 1, "template placeholder missing"
os.makedirs("lifepay-os-roadmap", exist_ok=True)
open("lifepay-os-roadmap/index.html", "w", encoding="utf-8").write(html.replace("/*DATA*/", blob, 1))
print(f"{len(rows)} issues")
