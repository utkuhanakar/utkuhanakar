"""Section pieces in the same pixel world: headings, garland, buttons, advent calendar,
footprints (contribution graph), lantern (streak), and the visitor scenes
(snowmen, snowball board, named lights).
"""

from __future__ import annotations

import datetime as dt
import math

from pixel import Canvas, PAL, S, blink, frames, glyph, px, snowfall, text_width, today

ICICLE = [0, 0, 2, 0, 0, 1, 0, 3, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0, 1, 0, 0, 2, 0]


def heading(title: str) -> str:
    sc = 2
    tw = text_width(title, sc)
    c = Canvas(max(tw + 8, 60), 20, "_")
    c.text(title, 4, 6, "n2", sc)
    for x in range(c.w):
        for y in range(c.h):
            if c.get(x, y) == "n2":
                c.set(x, y - 1, "n4")
                if c.get(x - 1, y) == "n2" and c.get(x + 1, y) == "n2" and x % 3 == 0:
                    c.set(x, y - 2, "n4")
                break
    base = 6 + 5 * sc
    for x in range(4, 4 + tw):
        if c.get(x, base - 1) == "n2":
            L = ICICLE[(x * 7) % len(ICICLE)]
            for k in range(L):
                c.set(x, base + k, "n3" if k < L - 1 else "t1")
    return c.svg(title)


COLORS = ["f3", "w3", "a3", "t1"]


def garland() -> str:
    c = Canvas(240, 10, "_")
    bulbs, i = [], 0
    for x0 in range(0, 240, 24):
        for j in range(24):
            t = j / 24
            y = 2 + round(16 * t * (1 - t))
            c.set(x0 + j, y, "m2")
            if j % 6 == 3:
                bulbs.append(f'<g>{px(x0 + j, y + 1, COLORS[i % 4], "", 1, 2)}{blink(1.9, (i % 5) * .43, .3)}</g>')
                i += 1
    return c.svg("A string of lights", "".join(bulbs))


def button(label: str, icon: list[str], key: dict[str, str]) -> str:
    w = 12 + text_width(label) + 14
    c = Canvas(w, 18, "_")
    c.rect(1, 2, w - 2, 15, "i2")
    c.rect(2, 3, w - 4, 13, "i3")
    for x in range(1, w - 1):
        c.set(x, 1, "n4")
        if x % 5 in (1, 2):
            c.set(x, 2, "n3")
    c.rect(1, 16, w - 2, 1, "i1")
    c.sprite(icon, key, 5, 6)
    c.text(label, 15, 7, "n4")
    return c.svg(label)


SNOWMAN_ICON = [".n.", "nnn", ".n.", "nnn", "nnn"]
SNOWBALL_ICON = [".n.", "nnn", "nnn", ".n."]
BULB_ICON = [".k.", "www", "www", ".w."]

ICONS = {
    "flake": ["n.n.n", ".nnn.", "nnnnn", ".nnn.", "n.n.n"],
    "candle": ["..y..", "..w..", ".ttt.", ".ttt.", ".ttt."],
    "gift": ["r.y.r", "rryrr", "rryrr", "yyyyy", "rryrr"],
    "star": ["..y..", ".yyy.", "yyyyy", ".y.y.", "y...y"],
}
ICON_KEY = {"n": "n4", "y": "w3", "w": "w4", "t": "n3", "r": "f3"}


def advent(days: dict[dt.date, int]) -> str:
    t = today()
    cols, dw, dh, gx, gy = 11, 20, 18, 4, 6
    c = Canvas(cols * (dw + 2) + 6, 3 * (dh + 3) + 8, "s1")
    over = []
    door_cols = ["f2", "a1", "i3", "p1"]
    for d in range(1, 32):
        i = d - 1
        x = gx + (i % cols) * (dw + 2)
        y = gy + (i // cols) * (dh + 3)
        date = dt.date(t.year, 12, d)
        c.rect(x, y, dw, dh, "w0")
        if date <= t:
            c.rect(x + 1, y + 1, dw - 2, dh - 2, "i0")
            n = days.get(date, 0)
            ic = "flake" if n == 0 else "candle" if n < 20 else "gift" if n < 60 else "star"
            c.sprite(ICONS[ic], ICON_KEY, x + 8, y + 4)
            c.rect(x + 1, y + 1, 3, dh - 2, door_cols[i % 4])
            c.text(str(d), x + 5, y + dh - 6, "t0")
            if date == t:
                over.append(f'<g>{px(x - 1, y - 1, "w3", "", dw + 2, 1)}{px(x - 1, y + dh, "w3", "", dw + 2, 1)}'
                            f'{px(x - 1, y, "w3", "", 1, dh)}{px(x + dw, y, "w3", "", 1, dh)}{blink(1.4, 0, .2)}</g>')
        else:
            c.rect(x + 1, y + 1, dw - 2, dh - 2, door_cols[i % 4])
            c.rect(x + dw - 4, y + dh // 2, 1, 2, "w3")
            c.text(str(d), x + 3, y + 3, "n4")
        for xx in range(x, x + dw):
            c.set(xx, y - 1, "n4" if (xx + d) % 4 else "n3")
    return c.svg("December advent calendar: past days open, each holding an object sized to that day's commits.", "".join(over))


WALKER = ["..ff.", ".fFF.", ".fFFR", "..yy.", ".FFFR", ".FFFR", ".FFF.", ".k.k."]
WALK_KEY = {"f": "f0", "F": "f1", "R": "f3", "y": "fy", "k": "fk"}


def footprints(days: dict[dt.date, int]) -> str:
    dates = sorted(days)
    first = dates[0]
    weeks = (dates[-1] - first).days // 7 + 1
    cw, ch, gx, gy = 4, 6, 10, 8
    c = Canvas(gx * 2 + weeks * cw + 10, gy + 7 * ch + 12, "n2")
    for y in range(c.h):
        for x in range(c.w):
            c.px[y][x] = "n4" if (x * 37 + y * 101) % 97 == 0 else "n3" if (y * 9 + x // 7) % 31 == 0 else "n2"
    last = (gx, gy)
    span = max(1, (dates[-1] - first).days)
    for d in dates:
        n = days[d]
        if n == 0:
            continue
        wk, wd = (d - first).days // 7, d.isoweekday() % 7
        x, y = gx + wk * cw, gy + wd * ch
        age = (dates[-1] - d).days / span
        col = "n0" if age < .25 else "n1" if age < .6 else "t0"
        depth = 1 if n < 10 else 2
        c.rect(x, y + 1, 1, depth + 1, col)
        c.rect(x + 2, y + 3, 1, depth + 1, col)
        if n >= 40:
            c.set(x + 1, y, col)
            c.set(x + 3, y + 1, col)
        last = (x, y)
    wx, wy = last[0] + 4, last[1] - 4
    c.sprite(WALKER, WALK_KEY, wx, wy)
    c.text(first.strftime("%b %Y").lower(), gx, c.h - 7, "n1")
    c.text("today", c.w - gx - text_width("today"), c.h - 7, "n1")
    over = (f'<g>{px(wx + 5, wy + 5, "w3")}{px(wx + 5, wy + 6, "w4")}'
            f'<animate attributeName="opacity" values="1;.6;1;.8;1" dur=".7s" repeatCount="indefinite"/></g>')
    return c.svg("Contribution graph as footprints in snow. Older weeks are softened by fresh snow.",
                 over + snowfall(c.w, c.h, 24, 3))


SNOWMAN = ["...kkk...", "...kkk...", "..kkkkk..", "...nnn...", "..nknkn..", "..nnrrn..", "...nnn...",
           "..sssss..", ".nnnnnnn.", "nnnnknnnn", "nnnnnnnnn", "nnnnknnnn", ".nnnnnnn.", "..nnnnn.."]
SCARVES = ["f2", "a2", "w2", "p1", "t1"]


def snowmen(names: list[str]) -> str:
    rows = max(1, math.ceil((len(names) + 1) / 5))
    c = Canvas(240, 42 * rows, "s1")
    for r in range(rows):
        for y in range(28, 42):
            for x in range(240):
                c.px[r * 42 + y][x] = "n3" if y == 28 else "n2" if y < 33 else "n1"
    for i in range(rows * 5):
        r, k = divmod(i, 5)
        x, oy = 14 + k * 47, r * 42
        if i < len(names):
            key = {"k": "fk", "n": "n4", "r": "w2", "s": SCARVES[sum(map(ord, names[i])) % 5]}
            c.sprite(SNOWMAN, key, x + 6, oy + 15)
            label = names[i][:10]
            c.text(label, x + 11 - text_width(label) // 2, oy + 34, "i1")
        else:
            for yy in range(18, 29, 2):
                c.set(x + 10, oy + yy, "n1")
            c.text("yours", x + 1, oy + 34, "i3")
    return c.svg("Snowmen built by visitors, each labelled with a GitHub username.", snowfall(240, 28, 20, 7))


def snowballs(board: list[tuple[str, int]]) -> str:
    c = Canvas(240, 34, "s1")
    c.rect(80, 6, 80, 20, "fk")
    c.rect(81, 7, 78, 18, "w0")
    c.rect(86, 26, 2, 6, "w0")
    c.rect(152, 26, 2, 6, "w0")
    for x in range(80, 160):
        c.set(x, 5, "n4" if x % 6 else "n3")
    for x in range(240):
        c.set(x, 32, "n3")
        c.set(x, 33, "n2")
    if board:
        for i, (name, n) in enumerate(board[:3]):
            c.text(name[:12], 85, 9 + i * 6, "n3")
            c.text(str(n), 156 - text_width(str(n)), 9 + i * 6, "w3")
    else:
        c.text("no snowballs yet", 88, 10, "n3")
        c.text("be the first", 96, 17, "w3")
    for x, y in [(50, 28), (54, 28), (58, 28), (52, 25), (56, 25), (54, 22)]:
        c.sprite(SNOWBALL_ICON, {"n": "n4"}, x, y)
    return c.svg("Snowball fight leaderboard.")


def lights(names: list[str]) -> str:
    """A wire of bulbs; each visitor's bulb carries their name on a tag below it."""
    per = 6
    rows = math.ceil((len(names) + 1) / per)
    c = Canvas(240, 26 * rows, "s1")
    over = []
    for r in range(rows):
        oy = r * 26
        for x in range(240):
            t = (x % 40) / 40
            c.set(x, oy + 3 + round(12 * t * (1 - t)), "m2")
        for k in range(per):
            i = r * per + k
            x = 20 + k * 40
            y = oy + 6
            c.rect(x, y + 1, 1, 1, "fk")
            if i < len(names):
                col = COLORS[sum(map(ord, names[i])) % 4]
                over.append(f'<g>{px(x - 1, y + 2, col, "", 3, 3)}{blink(2.2, i * .37, .35)}</g>')
                label = names[i][:9]
                c.text(label, x + 1 - text_width(label) // 2, y + 9, "t1")
            else:
                c.rect(x - 1, y + 2, 3, 3, "i3")
                if i == len(names):
                    c.text("yours", x + 1 - text_width("yours") // 2, y + 9, "i3")
    return c.svg("Lights hung by visitors, each carrying a GitHub username.", "".join(over))


def lantern(days: dict[dt.date, int]) -> str:
    dates = sorted(days)
    streak = 0
    for d in reversed(dates):
        if days[d] > 0:
            streak += 1
        elif d != dates[-1]:
            break
    longest = cur = 0
    for d in dates:
        cur = cur + 1 if days[d] > 0 else 0
        longest = max(longest, cur)
    c = Canvas(240, 30, "s1")
    last30 = [days[d] for d in dates[-30:]]
    mx = max(last30) or 1
    for i, n in enumerate(last30):
        x = 96 + i * 4
        h = 0 if n == 0 else 2 + round(10 * math.log1p(n) / math.log1p(mx))
        for k in range(h):
            c.set(x, 24 - k, "w4" if k < 2 else "w3" if k < h * .6 else "f3")
            if k < h - 2:
                c.set(x + 1, 24 - k, "w2")
        c.set(x, 25, "n1")
        c.set(x + 1, 25, "n1")
    c.sprite([".k.", "kwk", "wYw", "wYw", "wYw", "kwk"], {"k": "fk", "w": "w3", "Y": "w4"}, 12, 10)
    c.text(f"lit {streak} nights in a row", 22, 10, "n3")
    c.text(f"longest {longest}", 22, 17, "n1")
    return c.svg(f"Lantern streak: {streak} nights in a row, longest {longest}.")


def by_the_fire(langs: list[tuple[str, float]]) -> str:
    """WakaTime, last 7 days: one stack of firewood per language, height = hours."""
    langs = [(n, h) for n, h in langs if h >= .1][:6]
    c = Canvas(240, 44, "s1")
    for x in range(240):
        c.set(x, 34, "n3")
        for y in range(35, 44):
            c.set(x, y, "n2" if y < 39 else "n1")
    mx = max((h for _, h in langs), default=1) or 1
    for i, (name, hours) in enumerate(langs):
        x = 14 + i * 38
        logs = max(1, round(8 * hours / mx))
        for k in range(logs):                                   # stacked logs, cut ends facing us
            y = 31 - k * 3
            off = 0 if k % 2 == 0 else 2
            for j in range(3 - (k % 2)):
                lx = x + off + j * 5
                c.rect(lx, y, 4, 3, "w0")
                c.rect(lx + 1, y + 1, 2, 1, "w2")
        label = name.lower()[:7]
        c.text(label, x + 7 - text_width(label) // 2, 37, "i1")
        c.text(f"{hours:.1f}h", x, 2 + max(0, 24 - logs * 3), "w3")
    if not langs:
        c.text("no wakatime data this week", 60, 18, "n1")
    return c.svg("WakaTime, last seven days, drawn as firewood stacked by language.")
