"""Header scene: a figure with a lantern on a frozen lake under the northern lights.

Data:
  aurora profile  = weekly commits over the past year (left = oldest)
  aurora gain     = last 7 days against the best 7-day run
  named stars     = people who starred my repositories
  corner text     = nights left until New Year
"""

from __future__ import annotations

import datetime as dt
import math

from pixel import Canvas, S, dither, frames, px, today, wrap

W, H = 240, 80
HORIZON = 55

RIDGE_KEYS = [6, 8, 11, 14, 13, 17, 21, 19, 15, 12, 10, 9, 11, 9, 7, 6, 5, 6, 8, 12, 16, 18, 15, 13, 10, 8, 7, 9, 12, 10, 8, 6]
NEAR_KEYS = {176: 3, 184: 5, 192: 8, 200: 10, 208: 9, 216: 12, 224: 10, 232: 7, 239: 6}
STARS = [
    (6, 4, 1), (19, 11, 1), (31, 3, 2), (44, 15, 1), (58, 6, 1), (71, 2, 1), (83, 12, 1), (97, 4, 2),
    (109, 9, 1), (121, 2, 1), (134, 14, 1), (147, 5, 1), (160, 10, 2), (173, 3, 1), (186, 13, 1),
    (198, 6, 1), (211, 2, 2), (223, 11, 1), (234, 5, 1), (14, 22, 1), (66, 24, 1), (128, 21, 1),
    (192, 23, 1), (229, 19, 1), (39, 30, 1), (102, 29, 1), (169, 31, 1), (216, 33, 1),
]
NAMED_STAR_SPOTS = [(150, 4), (96, 9), (196, 12), (60, 13), (122, 15), (176, 6), (30, 9), (214, 17)]

FIGURE = [
    "...ff....", "..fFFf...", "..fFFRf..", "..fFFRf..", "...yyy...", "..FFFFR..", ".fFFFFRR.", ".fFFFFRR.",
    ".fFFFFR.R", ".fFFFFR.R", ".fFFFFR..", "..fFFFR..", "..FFFF...", "..k..k...", "..k..k...", ".kk..kk..",
]
FIG_KEY = {"f": "f0", "F": "f1", "R": "f3", "y": "fy", "k": "fk"}
LANTERN = [
    [".k.", "kwk", "wYw", "wYw", "kwk"],
    [".k.", "kwk", "YYw", "wYw", "kwk"],
    [".k.", "kwk", "wYY", "wYw", "kwk"],
]
LAN_KEY = {"k": "fk", "w": "w3", "Y": "w4"}
PINE_A = ["..x..", "..x..", ".xxx.", "..x..", ".xxx.", "xxxxx", "..x.."]
PINE_B = [".x.", ".x.", "xxx", ".x.", "xxx", ".x."]
PINES = [(2, "A"), (6, "B"), (9, "A"), (15, "B"), (19, "B"), (31, "A"), (36, "B"), (63, "B"), (67, "A"),
         (71, "B"), (118, "B"), (184, "A"), (189, "B"), (193, "A"), (199, "A"), (204, "B"), (211, "A"),
         (216, "B"), (220, "A"), (227, "B"), (231, "A"), (236, "B")]
DRIFT_L = {68: (0, 30), 69: (0, 41), 70: (0, 49), 71: (0, 55), 72: (0, 60), 73: (0, 66), 74: (0, 70),
           75: (0, 75), 76: (0, 79), 77: (0, 83), 78: (0, 86), 79: (0, 88)}
DRIFT_R = {72: (214, 240), 73: (205, 240), 74: (198, 240), 75: (192, 240), 76: (187, 240),
           77: (183, 240), 78: (180, 240), 79: (178, 240)}
FIG_X, FIG_Y = 154, 51


def interp(keys: list[int], step: int, x: int) -> int:
    i = min(len(keys) - 2, x // step)
    return round(keys[i] + (keys[i + 1] - keys[i]) * (x - i * step) / step)


def smooth(prof: list[float]) -> list[float]:
    out = []
    for x in range(W):
        wk = x / W * (len(prof) - 1)
        num = den = 0.0
        for i, v in enumerate(prof):
            g = math.exp(-((i - wk) / 2.2) ** 2)
            num += g * v
            den += g
        out.append(num / den)
    return out


def aurora_value(sm: list[float], x: int, y: int, phase: float, gain: float) -> tuple[float, bool]:
    v = sm[x]
    bottom = 31 + 3 * math.sin(x / 23 + phase * .5) + 1.5 * math.sin(x / 9 - phase * .8)
    ray = max(0.0, math.cos(x * .37 + phase * 1.3)) ** 10 + .6 * max(0.0, math.cos(x * .23 - phase * .9 + 1.7)) ** 12
    height = 7 + 20 * v + 11 * ray * (.4 + v)
    top = bottom - height
    if y > bottom + 1 or y < top - 2:
        return 0.0, False
    t = min(1.0, max(0.0, (bottom - y) / height))
    rays = .7 + .3 * math.cos(x * .45 + phase * 1.7) * math.cos(x * .17 - phase * .6)
    val = (1 - t) ** 1.8 * rays * gain * (.6 + .5 * v)
    if bottom - 1 <= y <= bottom:
        val = max(val, .85 * gain * (.6 + .4 * v))
    if y > bottom:
        val *= .35
    return max(0.0, val), (t > .8 and v > .45)


def paint(sm: list[float], gain: float, phase: float) -> Canvas:
    c = Canvas(W, H, "s0")
    sky = ["s0", "s1", "s2", "s3", "s4"]
    aur = ["s3", "a0", "a1", "a2", "a3", "a4"]
    for y in range(HORIZON):
        for x in range(W):
            c.px[y][x] = dither(y / HORIZON, x, y, sky)
            v, fringe = aurora_value(sm, x, y, phase, gain)
            if v > .06:
                c.px[y][x] = dither(v, x, y, ["p0", "p1"] if fringe else aur)
    for x in range(W):
        h = interp(RIDGE_KEYS, 8, x)
        for y in range(HORIZON - h, HORIZON):
            c.px[y][x] = "m1"
        c.px[HORIZON - h][x] = "m2"
    keys = sorted(NEAR_KEYS)
    for x in range(keys[0], W):
        a = max(k for k in keys if k <= x)
        b = min([k for k in keys if k > x] or [239])
        h = round(NEAR_KEYS[a] + (NEAR_KEYS.get(b, 6) - NEAR_KEYS[a]) * (x - a) / max(1, b - a))
        for y in range(HORIZON - h, HORIZON):
            c.px[y][x] = "m0"
    for x in range(W):
        c.px[HORIZON][x] = "n0"
    for x0, kind in PINES:
        sp = PINE_A if kind == "A" else PINE_B
        for yy, row in enumerate(sp):
            for xx, ch in enumerate(row):
                if ch == "x":
                    c.set(x0 + xx, HORIZON - len(sp) + yy, "n1" if yy == 0 or (yy in (2, 4) and xx == 0) else "i0")
    ice = ["i0", "i1", "i2", "i3"]
    for y in range(HORIZON + 1, H):
        depth = (y - HORIZON) / (H - HORIZON)
        for x in range(W):
            base = dither(.15 + .55 * depth, x, y, ice)
            ry = 2 * HORIZON - y - 3
            if 0 <= ry < HORIZON and (y - HORIZON) % 3 != 2:
                v, _ = aurora_value(sm, x, ry, phase, gain)
                if v > .12:
                    base = dither(v * .8, x, y, ["i2", "a0", "a1", "a2"])
            c.px[y][x] = base
    for x0, y0, seg in ((30, 61, "rrdrrrurrdr"), (96, 64, "rrrdrrurrrr"), (196, 60, "rrdrrrdrr")):
        x, y = x0, y0
        for s in seg:
            c.set(x, y, "i3")
            x += 1
            y += 1 if s == "d" else -1 if s == "u" else 0
    for drift in (DRIFT_L, DRIFT_R):
        for y, (a, b) in drift.items():
            for x in range(a, b):
                edge = x == b - 1 or (y - 1 in drift and not (drift[y - 1][0] <= x < drift[y - 1][1]))
                c.px[y][x] = "n3" if edge else dither(.25 + .5 * (H - y) / 12, x, y, ["n0", "n1", "n2"])
    return c


def warm_glow(c: Canvas, cx: int, cy: int, r: int) -> None:
    warm = {"i0": "w0", "i1": "w0", "i2": "w1", "i3": "w1", "n0": "w1", "n1": "w2", "n2": "w2", "n3": "w3",
            "a0": "w1", "a1": "w1", "a2": "w2"}
    for y in range(max(HORIZON, cy - r), min(H, cy + r)):
        for x in range(max(0, cx - 3 * r), min(W, cx + 3 * r)):
            d = math.hypot((x - cx) / 3, y - cy) / r
            k = c.px[y][x]
            if k in warm and (d < .5 or (d < .8 and (x * 3 + y * 5) % 7 == 0)):
                c.px[y][x] = warm[k]


def diff_box(a: Canvas, b: Canvas) -> tuple[int, int, int, int] | None:
    xs, ys = [], []
    for y in range(H):
        for x in range(W):
            if a.px[y][x] != b.px[y][x]:
                xs.append(x)
                ys.append(y)
    return (min(xs), min(ys), max(xs) + 1, max(ys) + 1) if xs else None


def build(weekly: list[int], days: list[int], stargazers: list[str]) -> str:
    mx = max(weekly) or 1
    prof = [math.log1p(v) / math.log1p(mx) for v in weekly]
    peak = max(sum(days[i:i + 7]) for i in range(len(days) - 6)) or 1
    gain = .55 + .45 * min(1.0, sum(days[-7:]) / peak)
    sm = smooth(prof)
    t = today()
    nights = (dt.date(t.year + 1, 1, 1) - t).days
    corner = f"{nights} nights to {t.year + 1}" if t.month == 12 else f"winter {t.year}"

    def finish(c: Canvas) -> Canvas:
        for x, y, s in STARS:
            if c.px[y][x].startswith("s"):
                c.px[y][x] = "t1" if s == 2 else "t0"
        for name, (x, y) in zip(stargazers, NAMED_STAR_SPOTS):
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                c.set(x + dx, y + dy, "t2" if (dx, dy) == (0, 0) else "t1")
            c.text(name[:14], x + 4, y - 2, "tl")
        c.text(corner, 4, 4, "tl")
        c.sprite(FIGURE, FIG_KEY, FIG_X, FIG_Y)
        warm_glow(c, FIG_X + 9, FIG_Y + 17, 3)
        return c

    phases = [0.0, .55, 1.1, 1.65, 2.2, 2.75]
    canv = [finish(paint(sm, gain, p)) for p in phases]
    base = canv[0]
    over = [""]
    for cv in canv[1:]:
        box = diff_box(base, cv)
        over.append(cv.image(box) if box else "")
    lx, ly = FIG_X + 8, FIG_Y + 10
    lan = ["".join(px(lx + x, ly + y, LAN_KEY[ch]) for y, row in enumerate(sp) for x, ch in enumerate(row) if ch != ".")
           for sp in LANTERN]
    breath = (f'<g opacity="0">{px(FIG_X + 5, FIG_Y - 1, "n2")}{px(FIG_X + 6, FIG_Y - 2, "n1")}'
              f'<animate attributeName="opacity" values="0;.8;0;0" keyTimes="0;.08;.2;1" dur="4.5s" repeatCount="indefinite"/>'
              f'<animateTransform attributeName="transform" type="translate" values="0 0;0 {-2 * S};0 {-2 * S}" '
              f'keyTimes="0;.2;1" dur="4.5s" repeatCount="indefinite"/></g>')
    body = base.image() + frames(over, .6) + frames(lan, .18) + breath
    return wrap(W, H, "A figure with a lantern on a frozen lake under the northern lights. The aurora traces a year of "
                      "commits; each named star is someone who starred my repositories.", body)
