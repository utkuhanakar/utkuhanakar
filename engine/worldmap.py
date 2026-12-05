"""The map: projects drawn as places in the snow.

Each place reflects its repository:
  warm      pushed in the last 7 days -> lit windows, chimney smoke
  cooling   7..30 days                 -> dim lights, snow on the stands
  snowed    over 30 days               -> buried in snow, fire out
  drafting  no public history yet      -> scaffolding
Postcards are 2x crops of the same canvas with a postmark.
"""

from __future__ import annotations

import datetime as dt

from pixel import Canvas, S, blink, px, snowfall, text_width, today

W, H = 240, 124
OX, OY = 4, 4                      # inner map origin inside the frame


def state(last: dt.date | None) -> str:
    if last is None:
        return "drafting"
    d = (today() - last).days
    return "warm" if d < 7 else "cooling" if d <= 30 else "snowed"


def line(c: Canvas, pts, k: str, dash: int = 2) -> None:
    n = 0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        steps = max(abs(x1 - x0), abs(y1 - y0))
        for i in range(steps + 1):
            x = round(x0 + (x1 - x0) * i / max(1, steps))
            y = round(y0 + (y1 - y0) * i / max(1, steps))
            if n % (dash + 1) != dash:
                c.set(x, y, k)
            n += 1


PINE = ["..n..", ".nhn.", "..h..", ".nhhn", "hhhhh", "..t.."]
PINE_S = [".n.", "nhn", "hhh", ".t."]
PINE_KEY = {"n": "n4", "h": "g0", "t": "w0"}
FORESTS = [  # hand-placed clusters: (x, y, big?)
    (10, 22, 1), (16, 26, 0), (22, 21, 1), (8, 32, 0), (28, 28, 0), (14, 36, 1),
    (100, 18, 1), (106, 22, 0), (112, 17, 1), (118, 23, 0),
    (210, 24, 1), (216, 20, 0), (222, 26, 1), (228, 21, 1), (218, 32, 0), (226, 36, 0),
    (8, 100, 1), (14, 106, 0), (20, 99, 1), (12, 112, 0), (26, 108, 1),
    (150, 100, 1), (156, 106, 0), (162, 98, 1), (168, 104, 0), (224, 104, 1), (230, 110, 0),
    (96, 54, 0), (124, 62, 1), (132, 58, 0),
]
HILLS = [(60, 30, 14, 5), (176, 52, 12, 4), (120, 108, 16, 5), (200, 112, 10, 4)]
RIVER = [(4, 48), (14, 49), (26, 52), (34, 56), (44, 54), (56, 52), (66, 56), (74, 64), (82, 72), (94, 76),
         (108, 78), (118, 76), (126, 78)]
COMPASS = ["...n...", "...n...", "..nwn..", "nnwwwnn", "..nwn..", "...n...", "...n..."]


def terrain(c: Canvas) -> None:
    for y in range(H):
        for x in range(W):
            c.px[y][x] = "n4" if (x * 37 + y * 101) % 89 == 0 else "n3" if (y * 9 + x // 6) % 29 == 0 else "n2"
    # mountains: dark rock with snow caps and a lit left flank
    keys = [16, 18, 15, 20, 22, 19, 15, 12, 16, 20, 23, 19, 15, 13, 17, 15, 12, 18, 21, 17, 13, 15, 18, 14, 12, 13, 16, 14, 13, 12, 14]
    hs = []
    for x in range(W):
        i = min(len(keys) - 2, x // 8)
        hs.append(round(keys[i] + (keys[i + 1] - keys[i]) * (x - i * 8) / 8))
    for x in range(W):
        h = hs[x]
        lit = hs[min(W - 1, x + 3)] > h          # faces the light on the way up a slope
        for y in range(h):
            depth = h - y
            c.set(x, y, "n4" if depth <= 2 else "n3" if depth <= 3 and lit else "m2" if depth <= 5 else "m1")
    # soft hills: lit top-left, shadow bottom-right
    for hx, hy, rx, ry in HILLS:
        for yy in range(-ry, ry + 1):
            for xx in range(-rx, rx + 1):
                if (xx / rx) ** 2 + (yy / ry) ** 2 <= 1:
                    c.set(hx + xx, hy + yy, "n3" if xx + yy * 2 < -rx * .3 else "n1" if xx + yy * 2 > rx * .6 else "n2")
    # frozen lake with a fishing hole
    for yy in range(-10, 11):
        for xx in range(-26, 27):
            d = (xx / 26) ** 2 + (yy / 10) ** 2
            if d <= 1:
                c.set(150 + xx, 78 + yy, "n1" if d > .86 else "t1" if (xx - yy * 3) % 17 == 0 else "i3")
    for (x0, y0), (x1, y1) in zip(RIVER, RIVER[1:]):
        for x in range(x0, x1 + 1):
            y = round(y0 + (y1 - y0) * (x - x0) / max(1, x1 - x0))
            c.set(x, y - 1, "n1")
            c.set(x, y, "i3")
            c.set(x, y + 1, "i3" if x % 7 else "t1")
            c.set(x, y + 2, "n1")
    c.rect(141, 79, 3, 2, "i0")                                    # fishing hole
    c.sprite([".f.", "fFf", ".F.", "k.k"], {"f": "f1", "F": "f2", "k": "fk"}, 145, 74)
    line(c, [(144, 75), (142, 79)], "fk", 9)
    for x, y, big in FORESTS:
        sp = PINE if big else PINE_S
        c.rect(x + 1, y + len(sp), len(sp[0]), 1, "n1")              # shadow on snow
        c.sprite(sp, PINE_KEY, x, y)
    line(c, [(56, 70), (72, 70), (88, 62), (104, 48), (124, 40), (136, 38)], "n1")
    line(c, [(46, 78), (54, 88), (66, 96)], "n1")
    line(c, [(164, 44), (180, 56), (190, 66)], "n1")
    line(c, [(100, 104), (124, 98), (150, 92), (176, 88)], "n1")


def frame(c: Canvas, title: str) -> None:
    for x in range(W):
        for y in (0, 1, H - 2, H - 1):
            c.set(x, y, "m2" if y in (0, H - 1) else "n1")
    for y in range(H):
        for x in (0, 1, W - 2, W - 1):
            c.set(x, y, "m2" if x in (0, W - 1) else "n1")
    for cx, cy in ((2, 2), (W - 5, 2), (2, H - 5), (W - 5, H - 5)):
        c.rect(cx, cy, 3, 3, "w1")
        c.set(cx + 1, cy + 1, "w3")
    tw = text_width(title, 2)
    x0 = 8
    c.rect(x0, 6, tw + 8, 15, "m2")
    c.rect(x0 + 1, 7, tw + 6, 13, "n4")
    c.text(title, x0 + 4, 9, "m1", 2)
    c.sprite(COMPASS, {"n": "m2", "w": "w2"}, W - 18, H - 18)
    c.text("n", W - 16, H - 24, "m2")


def sign(c: Canvas, text: str, x: int, y: int) -> None:
    w = text_width(text) + 3
    c.rect(x + 1, y + 1, w, 7, "n1")
    c.rect(x, y, w, 7, "w0")
    c.rect(x + 1, y + 1, w - 2, 5, "w1")
    c.text(text, x + 2, y + 1, "n4")
    c.rect(x + w // 2, y + 7, 1, 3, "w0")


def smoke(x: int, y: int, n: int = 6, d: float = 4.0) -> str:
    out = []
    for i in range(n):
        bg = f"{-i * d / n:.2f}s"
        out.append(f'<g opacity=".6">{px(x, y, "n3", "", 2, 2)}'
                   f'<animateTransform attributeName="transform" type="translate" values="0 0;{2 * S} {-6 * S};{6 * S} {-12 * S}" dur="{d}s" begin="{bg}" repeatCount="indefinite"/>'
                   f'<animate attributeName="opacity" values=".7;.4;0" dur="{d}s" begin="{bg}" repeatCount="indefinite"/></g>')
    return "".join(out)


def lab(c: Canvas, x: int, y: int, st: str, over: list[str]) -> None:
    c.rect(x + 2, y + 18, 28, 2, "n1")                              # shadow
    c.rect(x, y + 6, 26, 12, "w1")
    for yy in range(y + 7, y + 18, 2):
        c.rect(x, yy, 26, 1, "w0")
    for k in range(6):
        c.rect(x - 2 + k, y + k, 30 - 2 * k, 1, "fk")
        c.rect(x - 1 + k, y + k, 28 - 2 * k, 1, "m1")
    c.rect(x - 1, y - 1, 28, 2, "n4")
    c.rect(x + 20, y - 5, 3, 6, "w0")
    c.rect(x + 20, y - 6, 3, 1, "n4")
    lit = "w3" if st == "warm" else "w1" if st == "cooling" else "i1"
    for wx in (x + 3, x + 18):
        c.rect(wx, y + 9, 5, 4, "fk")
        c.rect(wx + 1, y + 10, 3, 2, lit)
    c.rect(x + 11, y + 12, 4, 6, "fk")
    c.sprite(["rrr..", "rrrrr", "rrrrr", ".rrr.", ".nnn."], {"r": "f3", "n": "n4"}, x + 10, y + 6)
    if st == "warm":
        over.append(smoke(x + 20, y - 8))
        over.append(f'<g>{px(x + 4, y + 10, "w4", "", 3, 2)}{px(x + 19, y + 10, "w4", "", 3, 2)}{blink(2.4, 0, .6)}</g>')
    elif st == "snowed":
        c.rect(x - 1, y - 2, 28, 3, "n4")


def stadium(c: Canvas, x: int, y: int, st: str, over: list[str]) -> None:
    for yy in range(17):
        t = (yy - 8) / 8.5
        half = round(22 * max(0, 1 - t * t) ** .5)
        c.rect(x - half + 2, y + yy + 2, 2 * half, 1, "n1")
    for yy in range(16):
        t = (yy - 7.5) / 8
        half = round(22 * (1 - t * t) ** .5)
        c.rect(x - half, y + yy, 2 * half, 1, "m2" if yy > 3 else "n0")
        if 2 <= yy <= 13:
            inner = round(16 * (1 - ((yy - 7.5) / 6.5) ** 2) ** .5)
            c.rect(x - inner, y + yy, 2 * inner, 1, "g1" if yy % 2 else "g2")
    c.rect(x - 16, y + 7, 32, 1, "n4")
    c.rect(x - 1, y + 5, 2, 5, "n4")
    if st != "warm":
        for xx in range(x - 22, x + 22, 3):
            c.set(xx, y + 1, "n4")
            c.set(xx + 1, y + 14, "n4")
    lamp = "w4" if st == "warm" else "t0" if st == "cooling" else "i1"
    for lx, ly in ((x - 24, y - 2), (x + 23, y - 2), (x - 24, y + 14), (x + 23, y + 14)):
        c.rect(lx, ly, 1, 5, "fk")
        c.rect(lx - 1, ly - 1, 3, 1, lamp)
    if st == "cooling":
        over.append(f'<g>{px(x - 25, y - 3, "w3", "", 3, 1)}{px(x + 22, y - 3, "w3", "", 3, 1)}{blink(3.2, 0, .1)}</g>')


def camp(c: Canvas, x: int, y: int, st: str, over: list[str]) -> None:
    for tx in (x, x + 14, x + 28):
        c.rect(tx + 1, y + 8, 9, 1, "n1")
        for k in range(8):
            c.rect(tx + 4 - k // 2, y + k, 1 + k, 1, "w1" if k % 3 else "w0")
        c.rect(tx + 3, y + 5, 2, 3, "fk")
        if st == "snowed":
            for k in range(5):
                c.rect(tx + 3 - k // 2, y + k - 1, 2 + k, 1, "n4")
            c.rect(tx - 1, y + 7, 11, 2, "n3")
    c.rect(x + 24, y - 8, 2, 15, "w0")
    c.sprite(["rr", "yy", "rr"], {"r": "f2", "y": "fy"}, x + 24, y - 8)
    c.rect(x + 18, y + 10, 5, 2, "w0")
    if st == "snowed":
        c.rect(x + 18, y + 9, 5, 1, "n4")
    else:
        over.append(f'<g>{px(x + 20, y + 8, "w3", "", 1, 2)}{blink(.6, 0, .3)}</g>')


def pad(c: Canvas, x: int, y: int, st: str, over: list[str]) -> None:
    for yy in range(-9, 10):
        for xx in range(-16, 17):
            d = (xx / 16) ** 2 + (yy / 9) ** 2
            if d < 1:
                c.set(x + xx, y + yy, "n1" if d > .82 else "i2" if (xx + yy) % 5 else "i3")
    c.rect(x - 6, y + 4, 12, 2, "m2")
    c.rect(x - 1, y - 12, 3, 16, "n4")
    c.rect(x - 1, y - 6, 3, 1, "f3")
    c.rect(x - 1, y - 9, 3, 1, "f3")
    c.set(x, y - 13, "f3")
    c.rect(x - 2, y + 1, 1, 3, "f3")
    c.rect(x + 2, y + 1, 1, 3, "f3")
    for yy in range(y - 12, y + 4, 3):
        c.rect(x + 4, yy, 4, 1, "w0")
    c.rect(x + 4, y - 12, 1, 16, "w0")
    c.rect(x + 7, y - 12, 1, 16, "w0")
    c.sprite([".y.", "yyy", ".y."], {"y": "w3"}, x - 13, y - 10)
    over.append(f'<g>{px(x, y - 13, "w4")}{blink(1.2, 0, .1)}</g>')


DRAW = {"lab": lab, "stadium": stadium, "camp": camp, "pad": pad}
LAYOUT = {  # place kind, anchor, sign position, postcard crop
    "strike-lab": ("lab", (36, 50), (10, 72), (16, 34, 74, 70)),
    "fco": ("stadium", (140, 26), (122, 46), (118, 12, 176, 48)),
    "han-tribe": ("camp", (68, 92), (72, 110), (58, 72, 116, 108)),
    "bring-more-ice": ("pad", (200, 72), (170, 88), (176, 50, 234, 86)),
}


def build(projects: list[dict]) -> tuple[str, dict[str, str]]:
    c = Canvas(W, H, "n2")
    terrain(c)
    over: list[str] = []
    states, cards = {}, {}
    for p in projects:
        kind, (x, y), (sx, sy), _ = LAYOUT[p["key"]]
        last = dt.date.fromisoformat(p["last_push"]) if p.get("last_push") else None
        st = state(last)
        states[p["key"]] = (st, last)
        DRAW[kind](c, x, y, st, over)
        sign(c, p["label"], sx, sy)
    frame(c, "the north")
    for p in projects:
        st, last = states[p["key"]]
        cards[p["key"]] = postcard(c, p, st, last)
    return c.svg("Map of my projects as places in the snow. Active projects have smoke and lit windows; "
                 "untouched ones are snowed in.", "".join(over) + snowfall(W, H, 30, 11)), cards


def postcard(c: Canvas, p: dict, st: str, last: dt.date | None) -> str:
    x0, y0, x1, y1 = LAYOUT[p["key"]][3]
    cw, chh = x1 - x0, y1 - y0
    pc = Canvas(cw * 2 + 8, chh * 2 + 20, "n4")
    pc.rect(2, 2, cw * 2 + 4, chh * 2 + 4, "n1")
    for y in range(chh * 2):
        for x in range(cw * 2):
            pc.set(4 + x, 4 + y, c.get(x0 + x // 2, y0 + y // 2))
    pc.text(p["label"], 4, chh * 2 + 11, "i1")
    days = (today() - last).days if last else None
    stamp = {"warm": "pushed today" if days == 0 else "pushed yesterday" if days == 1 else f"pushed {days}d ago",
             "cooling": f"pushed {days}d ago", "snowed": f"snowed in {days}d", "drafting": "in design"}[st]
    color = {"warm": "f3", "cooling": "w2", "snowed": "t0", "drafting": "p1"}[st]
    tw = text_width(stamp)
    sx = pc.w - tw - 6
    pc.rect(sx - 2, chh * 2 + 9, tw + 3, 9, color)
    pc.rect(sx - 1, chh * 2 + 10, tw + 1, 7, "n4")
    pc.text(stamp, sx, chh * 2 + 11, color)
    return pc.svg(f"Postcard: {p['label']}, {stamp}.")
