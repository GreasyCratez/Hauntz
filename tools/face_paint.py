#!/usr/bin/env python3
"""Hauntz: paint the flat print of the pedal's top (chassis/face.png, with chassis/ink.png as the ink mask).

python tools/face_paint.py   (then blender -b -P tools/render_pedal.py, see that file)

The Blender material lays face.png straight down on the box; ink.png tells it where there is printed enamel (not bare
metal). Original artwork: our ghost and wordmark, no maker marks. Positions come from face_geom.py (face units, 5 px
each). Fixed seeds, so every run draws the same print.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import face_art as art  # noqa: E402
import face_geom as G  # noqa: E402
import gc_mark  # noqa: E402

K = 5
GROUND = (178, 180, 185)             # the bare top: silver powder coat (the 3D box uses the same colour)
INK, GOLD = art.INK, art.GOLD
OUT = os.path.join(HERE, "chassis")


def px(v):
    return int(round(v * K))


class Layer:
    def __init__(self):
        self.im = Image.new("RGBA", (G.FW * K, G.FH * K), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def text(self, u, v, s, size, color=INK, face=art.SANS, anchor="mm", **kw):
        if "stroke_width" in kw:
            kw["stroke_width"] = max(1, int(kw["stroke_width"] * K))
        art.text(self.d, (u * K, v * K), s, int(round(size * K)), color, face, anchor, **kw)

    def tracked(self, u, v, s, size, color=INK, face=art.SANS, track=0.6):
        """Centred text with letter spacing (units)."""
        f = art.ImageFont.truetype(str(art.FONT_DIR / face), int(round(size * K)))
        widths = [self.d.textlength(c, font=f) for c in s]
        total = sum(widths) + track * K * (len(s) - 1)
        x = u * K - total / 2
        for c, w in zip(s, widths):
            self.d.text((x, v * K), c, font=f, fill=color, anchor="lm")
            x += w + track * K

    def line(self, pts, width, color=INK):
        self.d.line([(x * K, y * K) for x, y in pts], fill=color, width=max(1, int(round(width * K))), joint="curve")

    def spark(self, u, v, r, color=INK):
        art.spark(self.d, u * K, v * K, r * K, color)


def paint():
    os.makedirs(OUT, exist_ok=True)
    L = Layer()
    # jack captions on the top edge
    for u, cap in ((69, "OUT"), (133, "9V DC"), (214, "EXP"), (286, "IN")):
        L.text(u, 15, cap, 11, INK, art.SANS)
    # ghost and wordmark
    art.ghost(L.im, (px(12), px(34)), px(90))
    L.text(262, 62, "Hauntz!", 36, GOLD, art.SCRIPT, "mm", stroke_width=1.3, stroke_fill=INK)
    L.text(264, 97, "PHASE COMPUTER", 11.5, INK, art.TYPE, "mm")
    L.spark(322, 38, 5, INK)
    # knob ticks and gold legends
    for name, (u, v) in G.KNOBS.items():
        for ang in (-140, -70, 0, 70, 140):
            a = math.radians(ang - 90)
            L.line([(u + math.cos(a) * 35.0, v + math.sin(a) * 35.0), (u + math.cos(a) * 39.5, v + math.sin(a) * 39.5)], 0.8, (74, 77, 76))
        if name == "Volume":       # the gap under it is too narrow for a legend: it sits on its left
            L.text(u - 33, v + 2, name, 12.5, GOLD, "DejaVuSerif-Bold.ttf", "rm", stroke_width=0.3, stroke_fill=INK)
        else:
            L.text(u, v + 40, name, 12.5, GOLD, "DejaVuSerif-Bold.ttf", "mm", stroke_width=0.3, stroke_fill=INK)
    # expression target caption under the middle toggle, mode chart
    L.text(170, 249, "EXP TARGET", 10.5, INK, art.SANS)
    L.spark(80, 282, 8, INK)
    L.spark(260, 282, 8, INK)
    L.text(170, 278, "MODE SELECTORS", 12.5, INK, art.SANS)
    for i, (name, dirs, col) in enumerate(zip(art.MODE_NAMES, art.MODE_DIRECTIONS, art.MODE_INKS)):
        row = 297 + i * 14
        for x0, direction in zip((112, 228), dirs):
            L.line([(x0 - 3 * direction, row - 3.6), (x0 + 2.4 * direction, row), (x0 - 3 * direction, row + 3.6)], 1.2, col)
        L.text(170, row, name, 11, col, art.MED)
    # maker mark between the stomps, stomp captions
    mw = 96
    gc_mark.stamp(L.im, 170 * K - px(mw) // 2, px(376) - int(px(mw) / gc_mark.ASPECT) // 2, px(mw), INK)
    L.text(62, 402, "PAUSE", 10.5, INK, art.SANS)
    L.text(278, 402, "BYPASS", 10.5, INK, art.SANS)

    # the ground: silver powder coat, fine grain, a soft light fall-off
    rng = np.random.default_rng(76)
    h, w = G.FH * K, G.FW * K
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    lum = 1.0 + 0.035 * (1 - xx / w) - 0.03 * yy / h + rng.normal(0, 0.010, (h, w)).astype(np.float32)
    base = np.array(GROUND, np.float32)[None, None, :] * lum[..., None]
    ground = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    ground.alpha_composite(L.im)
    ground.convert("RGB").save(os.path.join(OUT, "face.png"), optimize=True)
    L.im.getchannel("A").point(lambda a: 255 if a > 40 else 0).filter(ImageFilter.GaussianBlur(0.8)).save(os.path.join(OUT, "ink.png"))
    print("face_paint: wrote", os.path.join(OUT, "face.png"))


if __name__ == "__main__":
    paint()
