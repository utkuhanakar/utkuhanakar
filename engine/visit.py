"""Apply one visitor action from an issue to data/state.json.

Input (environment, set by the workflow from the issue event):
  ISSUE_TITLE  expected "winter|snowman", "winter|snowball" or "winter|light"
  ISSUE_USER   the issue author's login (the only visitor data that is ever stored)
Nothing from the issue body is read or stored.
"""

from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from pixel import DATA, today  # noqa: E402

LOGIN = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")
MAX_NAMES = 60


def apply(title: str, user: str) -> tuple[bool, str]:
    """Apply one action to data/state.json. Returns (changed, reply text)."""
    title = title.strip().lower()
    action = title.split("|", 1)[1].strip() if title.startswith("winter|") else ""
    if not LOGIN.match(user) or user.endswith("[bot]"):
        return False, "Sorry, this only works for regular GitHub accounts."
    if action not in ("snowman", "snowball", "light"):
        return False, "I did not recognise that. Use one of the buttons on the profile page."

    f = DATA / "state.json"
    state = json.loads(f.read_text(encoding="utf-8"))
    day = today().isoformat()
    if action == "snowman":
        if user in state["snowmen"]:
            return False, f"@{user}, you already have a snowman out there. It is still standing."
        if len(state["snowmen"]) >= MAX_NAMES:
            return False, "The field is full for this winter. Thank you for stopping by."
        state["snowmen"].append(user)
        msg = f"Thank you, @{user}. Your snowman is up; the profile page shows it once the images refresh."
    elif action == "light":
        if user in state["lights"]:
            return False, f"@{user}, your light is already on the wire."
        if len(state["lights"]) >= MAX_NAMES:
            return False, "The wire is full for this winter. Thank you for stopping by."
        state["lights"].append(user)
        msg = f"Thank you, @{user}. Your light is on the wire now."
    else:
        if state["snowball_last"].get(user) == day:
            return False, f"@{user}, one snowball a day. Come back tomorrow for another."
        state["snowballs"][user] = state["snowballs"].get(user, 0) + 1
        state["snowball_last"][user] = day
        n = state["snowballs"][user]
        msg = f"Thrown, @{user}. That is {n} snowball{'s' if n != 1 else ''} from you so far."
    f.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    return True, msg


def main() -> int:
    changed, msg = apply(os.environ.get("ISSUE_TITLE", ""), os.environ.get("ISSUE_USER", "").strip())
    print(("changed: " if changed else "unchanged: ") + msg)
    return 0 if changed else 3


if __name__ == "__main__":
    sys.exit(main())
