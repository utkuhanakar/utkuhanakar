"""Process every open visitor issue, not only the one that triggered the run.

  python engine/sweep.py collect   apply all open "winter|..." issues to data/state.json,
                                   remember the replies in $RUNNER_TEMP/replies.json
  python engine/sweep.py answer    after the redraw is pushed: comment on and close each one

A run that GitHub cancels (concurrency) loses nothing: its issues stay open
and the next run, at the latest the nightly one, picks them up.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(__file__))
from visit import apply  # noqa: E402

REPO = os.environ.get("GITHUB_REPOSITORY", "utkuhanakar/utkuhanakar")
STORE = os.path.join(os.environ.get("RUNNER_TEMP", tempfile.gettempdir()), "replies.json")


def gh(*args: str) -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True, encoding="utf-8").stdout


def collect() -> None:
    issues = json.loads(gh("issue", "list", "--repo", REPO, "--state", "open", "--limit", "100",
                           "--json", "number,title,author"))
    replies = []
    for it in sorted(issues, key=lambda i: i["number"]):
        if not it["title"].strip().lower().startswith("winter|"):
            continue
        author = it.get("author") or {}
        if author.get("is_bot"):
            changed, msg = False, "Sorry, this only works for regular GitHub accounts."
        else:
            changed, msg = apply(it["title"], author.get("login", ""))
        replies.append({"number": it["number"], "body": msg})
        print(f"#{it['number']}: {msg}")
    with open(STORE, "w", encoding="utf-8") as f:
        json.dump(replies, f)


def answer() -> None:
    if not os.path.exists(STORE):
        return
    with open(STORE, encoding="utf-8") as f:
        for r in json.load(f):
            gh("issue", "comment", str(r["number"]), "--repo", REPO, "--body", r["body"])
            gh("issue", "close", str(r["number"]), "--repo", REPO)


if __name__ == "__main__":
    {"collect": collect, "answer": answer}[sys.argv[1]]()
