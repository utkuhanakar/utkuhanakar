"""Shared pixel toolkit: palette, hand-drawn 3x5 font, canvas that renders to an
embedded PNG (pre-scaled with nearest neighbour), and small SVG overlay helpers
for the animated parts.
"""

from __future__ import annotations

import base64
import io
import os
import datetime as dt
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
ASSETS = ROOT / "assets"
S = 4  # screen pixels per art pixel


def today() -> dt.date:
    """Date in Türkiye (UTC+3). Override with PROFILE_TODAY=YYYY-MM-DD for previews."""
    if os.environ.get("PROFILE_TODAY"):
        return dt.date.fromisoformat(os.environ["PROFILE_TODAY"])
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=3)).date()


# hue-shifted ramps: shadows lean purple, lights lean cyan and yellow
PAL = {
    "s0": "#07081a", "s1": "#0b0d22", "s2": "#11132d", "s3": "#181a3a", "s4": "#20214a",
    "a0": "#123a46", "a1": "#1b5e5a", "a2": "#2f8f6e", "a3": "#5cc48a", "a4": "#b4f2c0",
    "p0": "#3a2458", "p1": "#6b3c86",
    "m0": "#141530", "m1": "#1c1d3e", "m2": "#2b2d5a",
    "i0": "#0d0f24", "i1": "#151834", "i2": "#1f2447", "i3": "#2e3662",
    "n0": "#2c2f5e", "n1": "#4a5288", "n2": "#7d8cc0", "n3": "#bccbe8", "n4": "#eef3ff",
    "w0": "#4b2f4a", "w1": "#8a4f4e", "w2": "#d08a55", "w3": "#ffd27a", "w4": "#fff1c2",
    "f0": "#2a1226", "f1": "#5c1f33", "f2": "#8e3040", "f3": "#c45a4a", "fy": "#d9a441", "fk": "#0e0b1a",
    "t0": "#5a6290", "tl": "#3b4275", "t1": "#a9b6e0", "t2": "#ffffff",
    "g0": "#1d3b33", "g1": "#2c5a45", "g2": "#3f7a55",
}
RGB = {k: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for k, v in PAL.items()}
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

# 3x5 font, hand-drawn. Wide glyphs carry their width as a trailing digit.
FONT = {
    "a": "010101111101101", "b": "110101110101110", "c": "011100100100011", "d": "110101101101110",
    "e": "111100110100111", "f": "111100110100100", "g": "011100101101011", "h": "101101111101101",
    "i": "111010010010111", "j": "001001001101010", "k": "101110100110101", "l": "100100100100111",
    "m": "10001110111010110001100015", "n": "10001110011010110011100015", "o": "010101101101010",
    "p": "110101110100100", "q": "010101101110011", "r": "110101110101101", "s": "011100010001110",
    "t": "111010010010010", "u": "101101101101111", "v": "101101101101010", "w": "10001100011010111011100015",
    "x": "101101010101101", "y": "101101010010010", "z": "111001010100111", "0": "111101101101111",
    "1": "010110010010111", "2": "110001010100111", "3": "110001010001110", "4": "101101111001001",
    "5": "111100110001110", "6": "011100110101010", "7": "111001010010010", "8": "111101111101111",
    "9": "010101011001110", "-": "000000111000000", "_": "000000000000111", ".": "000000000000010",
    "'": "010010000000000", ":": "000010000010000", "#": "101111101111101", "+": "000010111010000",
}


def glyph(ch: str) -> tuple[str, int]:
    g = FONT.get(ch, "")
    if len(g) in (21, 26):
        return g[:-1], int(g[-1])
    return g, 3


def text_width(s: str, scale: int = 1) -> int:
    return sum((glyph(ch)[1] + 1) if ch != " " else 3 for ch in s.lower()) * scale


def dither(v: float, x: int, y: int, ramp: list[str]) -> str:
    """Solid bands; dither only in a narrow seam between them."""
    v = max(0.0, min(0.9999, v)) * (len(ramp) - 1)
    i = int(v)
    f = v - i
    if f < .38:
        return ramp[i]
    if f > .62:
        return ramp[i + 1]
    return ramp[i + 1] if (x + y) % 2 == 0 else ramp[i]


class Canvas:
    def __init__(self, w: int, h: int, fill: str = "s1"):
        self.w, self.h = w, h
        self.px = [[fill] * w for _ in range(h)]

    def set(self, x: int, y: int, k: str) -> None:
        if 0 <= x < self.w and 0 <= y < self.h and k:
            self.px[y][x] = k

    def get(self, x: int, y: int) -> str:
        return self.px[y][x] if 0 <= x < self.w and 0 <= y < self.h else ""

    def rect(self, x, y, w, h, k):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, k)

    def sprite(self, rows: list[str], key: dict[str, str], ox: int, oy: int):
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != ".":
                    self.set(ox + x, oy + y, key[ch])

    def text(self, s: str, ox: int, oy: int, k: str, scale: int = 1) -> int:
        x = ox
        for ch in s.lower():
            if ch == " ":
                x += 3 * scale
                continue
            g, gw = glyph(ch)
            for i, bit in enumerate(g):
                if bit == "1":
                    self.rect(x + (i % gw) * scale, oy + (i // gw) * scale, scale, scale, k)
            x += (gw + 1) * scale
        return x - ox

    def png_uri(self, box: tuple[int, int, int, int] | None = None) -> str:
        x0, y0, x1, y1 = box or (0, 0, self.w, self.h)
        im = Image.new("RGBA", (x1 - x0, y1 - y0))
        im.putdata([(0, 0, 0, 0) if self.px[y][x] == "_" else (*RGB[self.px[y][x]], 255)
                    for y in range(y0, y1) for x in range(x0, x1)])
        im = im.resize(((x1 - x0) * S, (y1 - y0) * S), Image.NEAREST)
        buf = io.BytesIO()
        im.save(buf, "PNG", optimize=True)
        return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

    def image(self, box=None, extra: str = "") -> str:
        x0, y0, x1, y1 = box or (0, 0, self.w, self.h)
        return (f'<image x="{x0 * S}" y="{y0 * S}" width="{(x1 - x0) * S}" height="{(y1 - y0) * S}" '
                f'href="{self.png_uri(box)}" style="image-rendering:pixelated"{extra}/>')

    def svg(self, label: str, overlays: str = "") -> str:
        return wrap(self.w, self.h, label, self.image() + overlays)


def wrap(w: int, h: int, label: str, body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w * S} {h * S}" width="{w * S}" height="{h * S}" '
            f'shape-rendering="crispEdges" role="img" aria-label="{label}">{body}</svg>')


def px(x, y, k, extra="", w=1, h=1) -> str:
    return f'<rect x="{x * S}" y="{y * S}" width="{w * S}" height="{h * S}" fill="{PAL[k]}"{extra}/>'


def blink(period: float, phase: float, lo: float = .25) -> str:
    return (f'<animate attributeName="opacity" values="1;{lo};1" dur="{period:.1f}s" begin="{-phase:.2f}s" '
            f'repeatCount="indefinite"/>')


def snowfall(w: int, h: int, n: int, seed: int) -> str:
    out = []
    for i in range(n):
        x = (i * 53 + seed * 31) % w
        y = (i * 29 + seed * 17) % h
        d = 7 + (i * 7 % 6)
        frac = (y + 2) / (h + 4)
        out.append(f'<g>{px(x, y, "n3", " opacity=\".8\"")}<animateTransform attributeName="transform" type="translate" '
                   f'values="0 {-(y + 2) * S};{(i % 3 - 1) * 2 * S} {(h - y + 2) * S}" dur="{d}s" begin="{-frac * d:.2f}s" '
                   f'repeatCount="indefinite"/></g>')
    return "".join(out)


def frames(parts: list[str], step: float) -> str:
    """Discrete frame cycling; frame 0 is visible without animation support."""
    n = len(parts)
    kt = ";".join(f"{i / n:.4f}" for i in range(n))
    return "".join(
        f'<g opacity="{1 if i == 0 else 0}">{p}<animate attributeName="opacity" '
        f'values="{";".join("1" if j == i else "0" for j in range(n))}" keyTimes="{kt}" '
        f'dur="{step * n:.2f}s" calcMode="discrete" repeatCount="indefinite"/></g>'
        for i, p in enumerate(parts))
