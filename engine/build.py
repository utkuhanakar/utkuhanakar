"""Fetch data, draw every image, and write README.md from templates/README.md.

Tokens (all optional, read from the environment):
  GH_TOKEN / GITHUB_TOKEN  GitHub API. A token with repo read access also sees
                           private repositories' last push dates; without it
                           the values already in data/projects.json are kept.
  WAKATIME_API_KEY         WakaTime stats for the last 7 days; section hidden without it.
Locally, with no token set, the GitHub CLI (`gh api`) is used.
"""

from __future__ import annotations

import base64
import datetime as dt
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))

import aurora  # noqa: E402
import kit  # noqa: E402
import worldmap  # noqa: E402
from pixel import ASSETS, DATA, ROOT, today  # noqa: E402

USER = "utkuhanakar"
REPO = f"{USER}/{USER}"
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")

QUERY = """query($login:String!){ user(login:$login){ contributionsCollection{
  contributionCalendar{ weeks{ contributionDays{ date contributionCount } } } } } }"""


def gh(path: str, body: dict | None = None):
    """GitHub REST or GraphQL. Returns parsed JSON, or None on 403/404."""
    if TOKEN:
        url = "https://api.github.com/" + path.lstrip("/")
        data = json.dumps(body).encode() if body else None
        req = urllib.request.Request(url, data=data, headers={
            "Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json", "User-Agent": "profile-build"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return None
            raise
    args = ["gh", "api", path]
    if body:
        args += ["-f", f"query={body['query']}"] + [f"-f{k}={v}" for k, v in body["variables"].items()]
    out = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
    return json.loads(out.stdout) if out.returncode == 0 else None


def contributions() -> dict[dt.date, int]:
    raw = gh("graphql", {"query": QUERY, "variables": {"login": USER}})
    cache = DATA / "contributions.json"
    if raw and raw.get("data"):
        days = {d["date"]: d["contributionCount"]
                for w in raw["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
                for d in w["contributionDays"]}
        cache.write_text(json.dumps(days, indent=0), encoding="utf-8")
    days = json.loads(cache.read_text(encoding="utf-8"))
    return {dt.date.fromisoformat(k): v for k, v in days.items()}


def stargazers() -> list[str]:
    cache = DATA / "stargazers.json"
    repos = gh(f"users/{USER}/repos?type=owner&per_page=100")
    ok = repos is not None
    names: list[str] = []
    for r in repos or []:
        if r.get("fork") or not r.get("stargazers_count"):
            continue
        gazers = gh(f"repos/{USER}/{r['name']}/stargazers?per_page=100")
        if gazers is None:              # token cannot read it: keep the last known list
            ok = False
            break
        for s in gazers:
            if s["login"] != USER and s["login"] not in names:
                names.append(s["login"])
    print("stargazers:", "updated" if ok else "kept from cache", len(names) if ok else "")
    if ok:
        cache.write_text(json.dumps(names, indent=2), encoding="utf-8")
    return json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else []


def repo_map() -> dict[str, str]:
    """Project key -> repository name. Kept out of the public repo: Actions variable
    PROFILE_REPOS in CI, the git-ignored .repos.local.json locally."""
    raw = os.environ.get("PROFILE_REPOS")
    local = ROOT / ".repos.local.json"
    if not raw and local.exists():
        raw = local.read_text(encoding="utf-8")
    try:
        return json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        return {}


def projects() -> list[dict]:
    f = DATA / "projects.json"
    items = json.loads(f.read_text(encoding="utf-8"))
    repos = repo_map()
    for p in items:
        name = repos.get(p["key"])
        if name:
            r = gh(f"repos/{USER}/{name}")
            if r and r.get("pushed_at"):
                p["last_push"] = r["pushed_at"][:10]
    f.write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return items


def wakatime() -> list[tuple[str, float]] | None:
    key = os.environ.get("WAKATIME_API_KEY")
    if not key:
        print("wakatime: no key")
        return None
    req = urllib.request.Request("https://wakatime.com/api/v1/users/current/stats/last_7_days", headers={
        "Authorization": "Basic " + base64.b64encode(key.encode()).decode(), "User-Agent": "profile-build"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            stats = json.load(r)["data"]
    except urllib.error.HTTPError as e:
        print("wakatime: HTTP", e.code)          # status only, never the key
        return None
    except (urllib.error.URLError, KeyError, ValueError) as e:
        print("wakatime:", type(e).__name__)
        return None
    print("wakatime: ok,", len(stats.get("languages", [])), "languages")
    return [(l["name"], l["total_seconds"] / 3600) for l in stats.get("languages", [])]


def issue_link(action: str, what: str) -> str:
    q = urllib.parse.urlencode({
        "title": f"winter|{action}",
        "body": f"Press **Submit new issue** below. A small bot will {what} within a minute or two, "
                f"and close this issue. Nothing else is needed.\n\nOnly your GitHub username is used.",
    })
    return f"https://github.com/{REPO}/issues/new?{q}"


def section(tpl: str, name: str, keep: bool) -> str:
    start, end = f"<!-- {name} -->", f"<!-- /{name} -->"
    a, b = tpl.index(start), tpl.index(end) + len(end)
    return tpl[:a] + (tpl[a + len(start):b - len(end)] if keep else "") + tpl[b:]


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    days = contributions()
    dates = sorted(days)
    weekly = [sum(days.get(dates[0] + dt.timedelta(days=w * 7 + d), 0) for d in range(7))
              for w in range((dates[-1] - dates[0]).days // 7 + 1)]
    daylist = [days[d] for d in dates]
    stars = stargazers()
    items = projects()
    state = json.loads((DATA / "state.json").read_text(encoding="utf-8"))
    board = sorted(state["snowballs"].items(), key=lambda kv: (-kv[1], kv[0]))
    waka = wakatime()
    t = today()

    out = {
        "aurora.svg": aurora.build(weekly, daylist, stars),
        "garland.svg": kit.garland(),
        "heading-map.svg": kit.heading("the map"),
        "heading-snow.svg": kit.heading("leave something in the snow"),
        "heading-advent.svg": kit.heading("advent"),
        "heading-footprints.svg": kit.heading("footprints"),
        "heading-lantern.svg": kit.heading("lantern"),
        "btn-snowman.svg": kit.button("build a snowman", kit.SNOWMAN_ICON, {"n": "n4"}),
        "btn-snowball.svg": kit.button("throw a snowball", kit.SNOWBALL_ICON, {"n": "n4"}),
        "btn-light.svg": kit.button("hang a light", kit.BULB_ICON, {"k": "fk", "w": "w3"}),
        "lights.svg": kit.lights(state["lights"]),
        "snowmen.svg": kit.snowmen(state["snowmen"]),
        "snowballs.svg": kit.snowballs(board),
        "footprints.svg": kit.footprints(days),
        "lantern.svg": kit.lantern(days),
    }
    if t.month == 12:
        out["advent.svg"] = kit.advent(days)
    if waka is not None:
        out["fire.svg"] = kit.by_the_fire(waka)
    map_svg, cards = worldmap.build(items)
    out["map.svg"] = map_svg
    for k, v in cards.items():
        out[f"card-{k}.svg"] = v
    for name, svg in out.items():
        (ASSETS / name).write_text(svg, encoding="utf-8")

    tpl = (ROOT / "templates" / "README.md").read_text(encoding="utf-8")
    tpl = section(tpl, "advent", t.month == 12)
    tpl = section(tpl, "fire", waka is not None)
    cells = []
    for p in items:
        cells.append(f'<img src="assets/card-{p["key"]}.svg" width="100%" alt="{p["title"]}"><br>\n'
                     f'<b>{p["title"]}</b> &middot; {p["stack"]}<br>\n<sub>{p["text"]}</sub>')
    rows = "".join(f"<tr>\n<td width=\"50%\" valign=\"top\">\n{cells[i]}\n</td>\n<td width=\"50%\" valign=\"top\">\n"
                   f"{cells[i + 1] if i + 1 < len(cells) else ''}\n</td>\n</tr>\n" for i in range(0, len(cells), 2))
    plist = "\n".join(f"- **{p['title']}** &middot; {p['stack']}<br><sub>{p['text']}</sub>" for p in items)
    readme = (tpl.replace("{{cards}}", f"<table>\n{rows}</table>")
                 .replace("{{projects}}", "**In progress** &middot; <sub>private for now</sub>\n\n" + plist)
                 .replace("{{snowman_link}}", issue_link("snowman", "build your snowman"))
                 .replace("{{snowball_link}}", issue_link("snowball", "count your snowball"))
                 .replace("{{light_link}}", issue_link("light", "hang your light"))
                 .replace("{{december_link}}", f"https://github.com/{USER}?tab=overview&from={t.year}-12-01&to={t.year}-12-31")
                 .replace("{{week}}", str(sum(daylist[-7:]))))
    (ROOT / "README.md").write_text(readme, encoding="utf-8")
    kb = {k: round(len(v) / 1024) for k, v in out.items()}
    print("built", len(out), "images,", sum(kb.values()), "KB total; largest:", sorted(kb.items(), key=lambda kv: -kv[1])[:3])


if __name__ == "__main__":
    main()
