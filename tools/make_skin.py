#!/usr/bin/env python3
"""Hauntz skin: writes Plugin Skins (TUI.json, Q-Links.json, every PNG) from code, plus screen previews.

0.2.0: the pedal as a 3D object, the Howlz / Junkz route (handbook references/pedal-3d-process.md). tools/chassis/pedal.png
is a path-traced colour plate of our own model (tools/render_pedal.py, Blender; the print is tools/face_paint.py): a
silver die-cast box under a screen print, five fluted knobs, three chrome mini toggles, two lamps, two chrome footswitches
and the Greasy.wtf mark between them. The plate and its anchors.json are checked in, so this script needs only Pillow and
numpy. Live on the pedal: the five knob pointers (film strips drawn in the plate's perspective), the three toggles (rendered
positions), both lamps and both footswitches.

The CONTROL DECK on the right holds the Q-Link columns. PEDAL (fnKey 0): Action / Mode / Pause, Volume / Mix / Xpd,
Feedback, Poles / Engage. SECRET (fnKey 1) and MIDI (fnKey 2) show the same pedal with their own decks. BENT (fnKey 3):
tools/bent_board.py + tools/bent_spec.py, untouched. Q-Links.json is byte-identical to 0.1.1.

0.2.2: the pedal pages lie on the butcher-block desk (tools/chassis/desk.png, tools/desk_wood.py) with wood showing
round the deck; the pedal is at 95 %. BENT is untouched.

Usage:  make_skin.py <build/params.json> <out skins dir> [--preview <dir>]
"""

import argparse
import json
import math
import os
import shutil
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.environ.get("MPC_SDK") or os.path.join(HERE, "..", "..", ".."), "tools"))
from gen_ui import (Obj, obj, dump_json, entry, component_definition, action, knob_filmstrip_data,  # noqa: E402
                    button_data, knob_overlay_data, menu_overlay_data, overlay_component)
import bent_board  # noqa: E402
import bent_spec   # noqa: E402
import face_art as art  # noqa: E402  mode names, directions and colours only

FONT_SEMI = os.path.join(HERE, "fonts", "BarlowSemiCondensed-SemiBold.ttf")
FONT_MED = os.path.join(HERE, "fonts", "BarlowSemiCondensed-Medium.ttf")
FONT_ARCHIVO = os.path.join(HERE, "fonts", "ArchivoBlack-Regular.ttf")

PARAMS = ["Volume", "Action", "Mix", "Feedback", "Poles", "Mode", "Xpd", "Pause", "Engage",
          "Shape", "Screech", "Attack", "Spread", "Expression", "Exp On", "Sync",
          "Drift", "Howl", "Slip", "Invert", "Ghost", "Crush", "Route", "Bend"]
P = {n: i for i, n in enumerate(PARAMS)}
CHOICES = {"Mode": ["Standard", "Manual", "Env Up", "Env Down"], "Route": ["Stock", "Notch", "Sing"]}
BOOLS = {"Xpd": ["Action", "Poles"], "Pause": ["Run", "Hold"], "Engage": ["Bypassed", "On"],
         "Exp On": ["Off", "Plugged"], "Sync": ["Free", "MPC"], "Bend": ["Off", "On"]}


def H(name):
    return "Parameter %d" % P[name]


def font(path, size):
    return ImageFont.truetype(path, int(round(size)))


def rgba(rgb, a=255):
    return tuple(rgb) + (a,)


def argb(rgb, a=255):
    return "%02x%02x%02x%02x" % (a, rgb[0], rgb[1], rgb[2])

SS = 4
PS = 3
INK = (20, 20, 22)
SILVER = (220, 222, 226)
SILVER_DIM = (150, 152, 158)
RED = (232, 54, 46)
VALUE = (236, 238, 242)
ALU = (192, 194, 196)
KNOB_BASE, KNOB_LIT = (30, 30, 32), (112, 112, 118)
W, HT = 1280, 628
CHASSIS = os.path.join(HERE, "chassis")
with open(os.path.join(CHASSIS, "anchors.json"), encoding="utf-8") as _f:
    ANCH = json.load(_f)
FACE_S = 80                               # a face knob's film strip cell (pointer only)

MARGIN = 26                               # wood showing round the deck
GAP = 22                                  # wood between the pedal and the deck


def _pedal_right():
    """The pedal's right-most solid pixel on the screen, read off the plate."""
    a = np.asarray(Image.open(os.path.join(CHASSIS, "pedal.png")).convert("RGBA"))[..., 3]
    return int(np.where((a > 200).any(axis=0))[0].max())


# The deck: right of the pedal, on the desk
PX, PY = _pedal_right() + GAP, MARGIN
PW, PH = W - MARGIN - PX, HT - 2 * MARGIN
COL_X0, COL_PITCH = PX + 15, 183          # Q-Link frames 162 wide, 21 apart
CELL_W = 150
QPAD = 6
P_ROWS, P_CELL_H, P_KNOB = (106, 259, 412), 140, 72     # three rows
P_NAME_Y, P_VAL_Y = 92, 106
O_ROWS, O_CELL_H, O_KNOB = (106, 223, 340, 457), 112, 56  # four rows
O_NAME_Y, O_VAL_Y = 72, 86
VAL_W, VAL_H = 132, 24
MODE_LIGHT = [(120, 200, 206), (232, 176, 100), (232, 126, 138), (182, 156, 232)]
MODE_TEXT = ["STANDARD", "MANUAL", "ENV UP", "ENV DOWN"]

def mix(c1, c2, t):
    return tuple(int(round(c1[i] + (c2[i] - c1[i]) * t)) for i in range(3))


def tracked(d, xy, text, fnt, fill, track=1.5, anchor="mm"):
    """Text with letter spacing. anchor 'mm' = centred on xy."""
    widths = [d.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + track * (len(text) - 1)
    x = xy[0] - total / 2 if anchor[0] == "m" else (xy[0] - total if anchor[0] == "r" else xy[0])
    asc, desc = fnt.getmetrics()
    y = xy[1] - (asc + desc) / 2 + desc * 0.35 if anchor[1] == "m" else xy[1]
    for ch, w_ in zip(text, widths):
        d.text((x, y), ch, font=fnt, fill=fill)
        x += w_ + track
    return total


def downsample(im, w, h):
    return im.resize((w, h), Image.LANCZOS)


def linear(w, h, c1, c2, angle_deg=90):
    """Linear gradient; angle 90 = top to bottom, 0 = left to right."""
    a = math.radians(angle_deg)
    dx, dy = math.cos(a), math.sin(a)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    p = xx * dx + yy * dy
    t = (p - p.min()) / max(1e-6, p.max() - p.min())
    c1, c2 = np.array(c1, np.float32), np.array(c2, np.float32)
    arr = c1[None, None, :] + (c2 - c1)[None, None, :] * t[..., None]
    return Image.fromarray(np.clip(arr + 0.5, 0, 255).astype(np.uint8), "RGB")


def glaze(im, shape, box_or_pts, fill, width=0):
    """Composite a translucent ellipse / line / polygon over an RGBA image; returns the new image."""
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    if shape == "ellipse":
        od.ellipse(box_or_pts, fill=fill)
    elif shape == "line":
        od.line(box_or_pts, fill=fill, width=width)
    else:
        od.polygon(box_or_pts, fill=fill)
    return Image.alpha_composite(im, ov)


def hex_points(cx, cy, r, rot=0.0):
    return [(cx + r * math.cos(math.radians(60 * k + rot)), cy + r * math.sin(math.radians(60 * k + rot))) for k in range(6)]


def metal(big, cx, cy, r, base=168, amp=70, lobes=2, rot=-35.0, spin=True, seed=1, tint=(1.0, 1.0, 1.02)):
    """Polished or spun metal disc (RGBA, big x big): brightness swings round the angle (the room reflected in it),
    a lit top-left, fine concentric spin lines."""
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    rr = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)
    b = base + amp * np.cos(lobes * (ang - math.radians(rot)))
    b += 22 * np.cos(ang - math.radians(-135))                         # top-left light
    if spin:
        rng = np.random.default_rng(seed)
        rings = rng.normal(0, 1, 4096).astype(np.float32)
        idx = np.clip((rr / max(r, 1) * 4000).astype(np.int32), 0, 4095)
        b += 7 * rings[idx]
    b = np.clip(b, 0, 255)
    rgb = np.stack([b * tint[0], b * tint[1], b * tint[2]], -1)
    a = np.clip((r - rr) * 1.5, 0, 1) * 255
    arr = np.concatenate([np.clip(rgb, 0, 255), a[..., None]], -1).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")




# ------------------------------------------------------------------------------------------------------------------
# Hardware
# ------------------------------------------------------------------------------------------------------------------
def knob_strip(size, base, lit, frames=127, sweep=300.0, pointer=(252, 252, 250)):
    """The pedal's anodised-aluminium knob from above, lit from the top left: a knurled skirt (a fine diamond knurl with
    bright ticks on the lit side), a bevel, a smooth spun top with a concentric sheen and a white line pointer from the
    centre across the rim (the pointer's colour is a parameter: dark on the cream knobs, cream on the dark ones). Height map style: every pixel gets a shade from the light, then a colour from the shade."""
    big = size * SS
    c = big / 2
    R = big * 0.455
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32)
    dx, dy = xx - c, yy - c
    rr = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)
    rn = rr / R
    L = np.cos(ang - math.radians(-135))                       # +1 towards the light (top left)
    # skirt
    n_k = 54
    pat = 0.5 * (np.cos(n_k * ang + 24 * rn) + np.cos(n_k * ang - 24 * rn))
    lit_w = np.clip(L * 0.5 + 0.55, 0, 1.2)
    s_sk = 0.78 + 0.26 * L + 0.17 * pat * (0.55 + 0.45 * lit_w)
    s_sk += 0.34 * np.clip(pat - 0.50, 0, 1) * lit_w                       # bright ticks catch the light
    s_sk -= 0.30 * np.clip((rn - 0.93) / 0.07, 0, 1) * (1.15 - 0.6 * lit_w)    # rolled-off outer edge
    # top face
    t = np.clip(rn / 0.80, 0, 1)
    rng = np.random.default_rng(7)
    rings = rng.normal(0, 1, 2048).astype(np.float32)
    ridx = np.clip((rn * 2000).astype(np.int32), 0, 2047)
    s_top = 1.0 + 0.20 * L * t + 0.11 * np.cos(2 * (ang + math.radians(38))) * t ** 2 + 0.018 * rings[ridx]
    s_top += 0.018 * np.cos(rn * 60)
    bevel = np.clip((rn - 0.725) / 0.075, 0, 1)                           # the chamfer between top and skirt
    s_top += bevel * (0.46 * L - 0.04)
    shade = np.where(rn > 0.80, s_sk, s_top)
    shade = np.where(np.abs(rn - 0.80) < 0.012, 0.50, shade)               # the gap line between top and skirt
    base_a = np.array(base, np.float32)
    lit_a = np.array(lit, np.float32)
    dark_a = base_a * 0.18
    sh = shade[..., None]
    col = np.where(sh < 1.0, dark_a + (base_a - dark_a) * np.clip((sh - 0.2) / 0.8, 0, 1),
                   base_a + (lit_a - base_a) * np.clip((sh - 1.0) / 0.45, 0, 1))
    col += np.clip(sh - 1.45, 0, 1) * 160                                  # specular
    a = np.clip((R - rr) * 1.4, 0, 1) * 255
    body = Image.fromarray(np.concatenate([np.clip(col, 0, 255), a[..., None]], -1).astype(np.uint8), "RGBA")
    shadow = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse([c - R + big * 0.025, c - R + big * 0.06, c + R + big * 0.045, c + R + big * 0.085],
                                   fill=(30, 24, 16, 120))
    shadow = shadow.filter(ImageFilter.GaussianBlur(big * 0.03))
    ground = Image.alpha_composite(shadow, body)
    d0 = ImageDraw.Draw(ground)
    d0.ellipse([c - R, c - R, c + R, c + R], outline=tuple(int(v * 0.35) for v in base) + (200,), width=max(1, int(SS * 0.8)))
    strip = Image.new("RGBA", (size, size * frames), (0, 0, 0, 0))
    for fi in range(frames):
        v = fi / (frames - 1)
        an = math.radians(-90 - sweep / 2 + sweep * v)
        im = ground.copy()
        ux, uy = math.cos(an), math.sin(an)
        px, py = -uy, ux
        half = big * 0.036

        def quad(r0, r1, hw, ox=0.0, oy=0.0):
            return [(c + ux * r0 + px * hw + ox, c + uy * r0 + py * hw + oy), (c + ux * r1 + px * hw + ox, c + uy * r1 + py * hw + oy),
                    (c + ux * r1 - px * hw + ox, c + uy * r1 - py * hw + oy), (c + ux * r0 - px * hw + ox, c + uy * r0 - py * hw + oy)]
        dd = ImageDraw.Draw(im)
        dd.polygon(quad(R * 0.02, R * 0.90, half + SS * 0.9, SS * 0.7, SS * 0.9), fill=tuple(int(v * 0.30) for v in base) + (150,))   # slot shade
        dd.polygon(quad(R * 0.02, R * 0.90, half), fill=tuple(pointer) + (255,))                                                    # the white pointer
        dd.line([(c + ux * R * 0.04 + px * half * 0.55, c + uy * R * 0.04 + py * half * 0.55),
                 (c + ux * R * 0.88 + px * half * 0.55, c + uy * R * 0.88 + py * half * 0.55)], fill=tuple(min(255, v + 30) for v in pointer) + (255,), width=max(1, SS // 2))
        strip.paste(downsample(im, size, size), (0, fi * size))
    return strip



def stomp(size, pressed=False):
    """A round chrome footswitch from above, as on the pedal: a washer, a knurled collar, a dark gap, a polished bezel and a
    brushed, slightly domed cap. (The real pedal's collar is a hex nut; the brief asks for round.)"""
    big = size * SS
    c = big / 2
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    sh = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([c - big * 0.47 + SS * 2, c - big * 0.47 + SS * 5, c + big * 0.47 + SS * 2, c + big * 0.47 + SS * 5],
                               fill=(40, 32, 20, 130))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(big * 0.03)))
    im = Image.alpha_composite(im, metal(big, c, c, big * 0.485, base=160, amp=54, lobes=2, rot=-40, spin=False))   # washer
    d = ImageDraw.Draw(im)
    d.ellipse([c - big * 0.485, c - big * 0.485, c + big * 0.485, c + big * 0.485], outline=(96, 94, 92, 255), width=SS)
    im = Image.alpha_composite(im, metal(big, c, c, big * 0.43, base=196, amp=60, lobes=3, rot=-30, spin=False))     # collar
    d = ImageDraw.Draw(im)
    for k in range(72):                                                                                              # its knurl
        a = 2 * math.pi * k / 72
        lit = math.cos(a + math.radians(135))
        col = (255, 255, 255, int(40 + 90 * max(0.0, lit))) if k % 2 == 0 else (60, 60, 64, int(60 + 60 * max(0.0, -lit)))
        d.line([(c + math.cos(a) * big * 0.395, c + math.sin(a) * big * 0.395), (c + math.cos(a) * big * 0.428, c + math.sin(a) * big * 0.428)],
               fill=col, width=max(1, int(SS * 0.7)))
    d.ellipse([c - big * 0.43, c - big * 0.43, c + big * 0.43, c + big * 0.43], outline=(90, 90, 94, 255), width=SS)
    d.ellipse([c - big * 0.375, c - big * 0.375, c + big * 0.375, c + big * 0.375], fill=(44, 44, 48, 255))          # the gap
    im = Image.alpha_composite(im, metal(big, c, c, big * 0.355, base=158, amp=74, lobes=2, rot=140, spin=False))
    d = ImageDraw.Draw(im)
    d.ellipse([c - big * 0.355, c - big * 0.355, c + big * 0.355, c + big * 0.355], outline=(84, 84, 90, 255), width=SS)
    dy = SS * 2 if pressed else 0
    capr = big * (0.285 if not pressed else 0.27)
    d.ellipse([c - capr - SS * 2, c - capr - SS * 2 + dy, c + capr + SS * 2, c + capr + SS * 2 + dy], fill=(80, 80, 86, 255))
    im = Image.alpha_composite(im, metal(big, c, c + dy, capr, base=216, amp=30, lobes=2, rot=-40, spin=True, seed=3))
    sheen = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sheen).ellipse([c - capr * 0.62, c - capr * 0.70 + dy, c + capr * 0.05, c - capr * 0.10 + dy], fill=(255, 255, 255, 70))
    im = Image.alpha_composite(im, sheen.filter(ImageFilter.GaussianBlur(capr * 0.12)))
    return downsample(im, size, size)




def toggle_disc(big, c, pos, cy=None, vertical=False):
    """Mini toggle from above: knurled ring nut, hex nut, bushing, chrome bat (pos -1 / 0 / 1; vertical: +1 = up)."""
    cy = c if cy is None else cy
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    sh = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([c - big * 0.44 + SS * 2, cy - big * 0.44 + SS * 4, c + big * 0.44 + SS * 2, cy + big * 0.44 + SS * 4],
                               fill=(30, 24, 16, 110))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(SS * 3)))
    ring_r = big * 0.44
    im = Image.alpha_composite(im, metal(big, c, cy, ring_r, base=150, amp=45, lobes=1, rot=-135, spin=False))
    d = ImageDraw.Draw(im)
    for k in range(64):                                   # the knurl
        a = 2 * math.pi * k / 64
        lit = math.cos(a + math.radians(135))
        col = (255, 255, 255, int(50 + 70 * max(0.0, lit))) if k % 2 == 0 else (30, 30, 34, int(80 + 60 * max(0.0, -lit)))
        d.line([(c + math.cos(a) * ring_r * 0.78, cy + math.sin(a) * ring_r * 0.78),
                (c + math.cos(a) * ring_r * 0.99, cy + math.sin(a) * ring_r * 0.99)], fill=col, width=max(1, int(SS * 0.9)))
    d.ellipse([c - ring_r, cy - ring_r, c + ring_r, cy + ring_r], outline=(40, 40, 44, 220), width=SS)
    hx = hex_points(c, cy, big * 0.34, 0)
    m = Image.new("L", (big, big), 0)
    ImageDraw.Draw(m).polygon(hx, fill=255)
    nut = metal(big, c, cy, big * 0.34, base=180, amp=55, lobes=1, rot=-135, spin=False)
    nut.putalpha(ImageChops.multiply(nut.getchannel("A"), m))
    im = Image.alpha_composite(im, nut)
    d = ImageDraw.Draw(im)
    d.polygon(hx, outline=(70, 70, 76, 255))
    im = Image.alpha_composite(im, metal(big, c, cy, big * 0.20, base=170, amp=60, lobes=1, rot=-135, spin=False))
    d = ImageDraw.Draw(im)
    d.ellipse([c - big * 0.12, cy - big * 0.12, c + big * 0.12, cy + big * 0.12], fill=(34, 32, 36, 255))
    tip = (c, cy - pos * big * 0.27) if vertical else (c + pos * big * 0.27, cy)
    if pos:
        for k in range(16, 0, -1):
            t = k / 16
            w_ = big * (0.06 + 0.035 * (1 - t))
            px_ = c + (tip[0] - c) * t
            py_ = cy + (tip[1] - cy) * t
            col = mix((252, 252, 252), (120, 120, 128), 0.2 + 0.55 * (1 - t))
            d.ellipse([px_ - w_, py_ - w_, px_ + w_, py_ + w_], fill=rgba(col))
    ball = metal(big, tip[0], tip[1], big * (0.095 if pos else 0.125), base=200, amp=50, lobes=1, rot=-135, spin=False)
    im = Image.alpha_composite(im, ball)
    return glaze(im, "ellipse", [tip[0] - big * 0.05, tip[1] - big * 0.065, tip[0] + big * 0.0, tip[1] - big * 0.02], (255, 255, 255, 210))





def frame(img, k, frames):
    hh = img.height // frames
    return img.crop((0, k * hh, img.width, (k + 1) * hh))




FONT_NAME = "Titillium Web"


def label(kind, colour, height, just="horizontallyCentred verticallyCentred", style="SemiBold", text=None, handle="Data"):
    pairs = [("version", 1),
             ("textStyle", obj(("version", 1),
                               ("font", obj(("version", 1), ("name", FONT_NAME), ("style", style), ("height", float(height)))),
                               ("colour", colour), ("justification", just), ("case", "Original"))),
             ("type", kind), ("handleName", handle)]
    if text is not None:
        pairs.append(("text", text))
    return Obj(pairs)


def focus_child(w, h, accent=(255, 255, 255)):
    return entry("focus", "Focus", obj(("version", 1), ("backgroundColour", "18ffffff"), ("outlineColour", argb(accent)),
                                       ("backgroundInset", 2.0), ("outlineThickness", 1.0)),
                 "0 0 %d %d" % (w, h), "No", "Show", "WhenFocussed")


def acts(overlay, qlink=True, double_click=True):
    a = []
    if qlink:
        a.append(action("Mouse Down", "Q-Link", "Data", ""))
    if double_click:
        a.append(action("Double Click", "Show Overlay", "Data", overlay))
    a.append(action("Enter Pressed", "Show Overlay", "Data", overlay))
    return a




def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def grid(w, h):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return xx + 0.5, yy + 0.5


def to_img(rgb, alpha=None):
    a = np.clip(rgb, 0, 255).astype(np.uint8)
    if alpha is None:
        return Image.fromarray(a, "RGB")
    return Image.fromarray(np.dstack([a, (np.clip(alpha, 0, 1) * 255).astype(np.uint8)]), "RGBA")


def value_noise(w, h, cell, rng, sx=1.0):
    cw = max(1, int(cell * sx))
    small = rng.random((h // cell + 3, w // cw + 3)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8), "L").resize((w + 2 * cw, h + 2 * cell), Image.BICUBIC)
    return np.asarray(im.crop((cw, cell, cw + w, cell + h)), np.float32) / 255.0


class Print:
    """Everything printed on the deck, drawn at 3x and reduced."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * PS, h * PS), (255, 255, 255, 0))
        self.d = ImageDraw.Draw(self.im)

    def text(self, xy, s, size, fill=SILVER, track=1.0, anchor="mm", path=FONT_SEMI):
        return tracked(self.d, (xy[0] * PS, xy[1] * PS), s, font(path, size * PS), rgba(fill), track * PS, anchor) / PS

    def line(self, pts, width=2.0, fill=SILVER):
        self.d.line([(x * PS, y * PS) for x, y in pts], fill=rgba(fill), width=max(1, int(round(width * PS))))

    def rect(self, box, fill=SILVER, radius=0.0, outline=None, width=1.0):
        b = [v * PS for v in box]
        if outline is not None:
            self.d.rounded_rectangle(b, radius=radius * PS, outline=rgba(outline), width=max(1, int(round(width * PS))))
        else:
            self.d.rounded_rectangle(b, radius=radius * PS, fill=rgba(fill))

    def flat(self):
        return downsample(self.im, self.w, self.h)


def deck_panel(w, h, seed=9):
    """The deck: a black screen-printed plate like the pedal's black fields, a faint brush in the paint, a silver
    double frame and four screws."""
    rng = np.random.default_rng(seed)
    v = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    lum = 1.0 + 0.10 * (value_noise(w, h, 1, rng, sx=60.0) - 0.5) + 0.12 * (value_noise(w, h, 80, rng) - 0.5) - 0.18 * v
    col = np.array(INK, np.float32)[None, None, :] * lum[..., None] + np.array([6.0, 6.0, 7.0])
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=16, fill=255)
    im = to_img(col).convert("RGBA")
    im.putalpha(m)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, w - 2, h - 2], radius=15, outline=(70, 72, 76, 255), width=2)
    d.rounded_rectangle([9, 9, w - 10, h - 10], radius=11, outline=rgba(SILVER_DIM), width=2)
    d.rounded_rectangle([14, 14, w - 15, h - 15], radius=8, outline=rgba(SILVER_DIM, 120), width=1)
    return im


def screw(size):
    big = size * SS
    c = big / 2
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    im = Image.alpha_composite(im, metal(big, c, c, big * 0.46, base=150, amp=60, lobes=1, rot=-135, spin=False))
    d = ImageDraw.Draw(im)
    d.ellipse([c - big * 0.46, c - big * 0.46, c + big * 0.46, c + big * 0.46], outline=(40, 40, 44, 255), width=SS)
    for a in (35, 125):
        t = math.radians(a)
        d.line([(c - math.cos(t) * big * 0.30, c - math.sin(t) * big * 0.30), (c + math.cos(t) * big * 0.30, c + math.sin(t) * big * 0.30)],
               fill=(36, 36, 40, 255), width=int(big * 0.09))
    return downsample(im, size, size)


def alu_card(w, h, seed=31):
    """A brushed aluminium card (the pedal's metal) with a black hairline frame."""
    rng = np.random.default_rng(seed)
    s = value_noise(w, h, 1, rng, sx=70.0) - 0.5
    v = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    lum = 1.0 + 0.09 * s + 0.06 * (value_noise(w, h, 60, rng) - 0.5) - 0.06 * v
    col = np.array(ALU, np.float32)[None, None, :] * lum[..., None]
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=10, fill=255)
    im = to_img(col).convert("RGBA")
    im.putalpha(m)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 6, w - 7, h - 7], radius=7, outline=rgba(INK), width=2)
    return im


def value_slot(w, h):
    """The window a live value sits in: a recessed black slot with a silver lower lip."""
    big = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    d.rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], radius=5 * SS, fill=(6, 6, 7, 255), outline=(90, 92, 98, 255), width=SS)
    d.line([(6 * SS, h * SS - 2 * SS), (w * SS - 6 * SS, h * SS - 2 * SS)], fill=(150, 152, 158, 120), width=SS)
    d.line([(6 * SS, 2 * SS), (w * SS - 6 * SS, 2 * SS)], fill=(0, 0, 0, 200), width=SS * 2)
    return downsample(big, w, h)



# ------------------------------------------------------------------------------------------------------------------
# Live parts on the rendered pedal (positions from tools/chassis/anchors.json)
# ------------------------------------------------------------------------------------------------------------------
def face_origin(name):
    c = ANCH["knobs"][name]["c"]
    return int(round(c[0] - FACE_S / 2.0)), int(round(c[1] - FACE_S / 2.0 + 6))


def face_pointer_strip(name, frames=127, sweep=300.0):
    """The ivory line on a rendered knob: along its top, then down its side where that side faces the camera. The
    knob's plane comes from projected points, so the line turns in the plate's own perspective."""
    a_ = ANCH["knobs"][name]
    c = np.array(a_["c"])
    ex, ey, ez = np.array(a_["ex"]) - c, np.array(a_["ey"]) - c, np.array(a_["ez"]) - c
    ox, oy = face_origin(name)
    strip = Image.new("RGBA", (FACE_S, FACE_S * frames), (0, 0, 0, 0))
    ivory = (244, 242, 226, 255)

    def px(rho, ang, down=0.0):
        v = c + ex * (rho * math.sin(ang)) + ey * (rho * math.cos(ang)) + ez * down
        return ((v[0] - ox) * SS, (v[1] - oy) * SS)

    wd = 3.0 * SS
    for fi in range(frames):
        ang = math.radians(-sweep / 2 + sweep * fi / (frames - 1))
        im = Image.new("RGBA", (FACE_S * SS, FACE_S * SS), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        top = [px(0.10, ang), px(0.66, ang)]
        d.line(top, fill=ivory, width=int(wd))
        for q in top:
            d.ellipse([q[0] - wd / 2, q[1] - wd / 2, q[0] + wd / 2, q[1] + wd / 2], fill=ivory)
        facing = -math.cos(ang)
        if facing > 0.02:
            al = int(255 * min(1.0, facing / 0.30))
            side = [px(0.70, ang, 0.0), px(0.88, ang, 0.10), px(0.98, ang, 0.34), px(0.99, ang, 0.80)]
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(lay).line(side, fill=(214, 212, 198, al), width=int(wd * 0.85), joint="curve")
            im.alpha_composite(lay)
        strip.paste(downsample(im, FACE_S, FACE_S), (0, fi * FACE_S))
    return strip


def toggle_patch(name, pos):
    """One rendered toggle position, feathered into the plate at its edges."""
    x0, y0, w, h = ANCH["toggles"][name]["patch"]
    im = Image.open(os.path.join(CHASSIS, "tog_%s_%d.png" % (name.lower(), pos))).convert("RGBA")
    if im.size != (w, h):
        raise ValueError("tog_%s_%d.png is %s, anchors.json says %s" % (name.lower(), pos, im.size, (w, h)))
    xx, yy = grid(w, h)
    edge = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy))
    im.putalpha(Image.fromarray((np.clip((edge - 1.0) / 6.0, 0, 1) * 255).astype(np.uint8), "L"))
    return im


def mode_patch_strip(side):
    """ModeL / ModeR: one film strip over the four Mode values; the bat leans right (">") or left ("<")."""
    name = "ModeL" if side == 0 else "ModeR"
    x0, y0, w, h = ANCH["toggles"][name]["patch"]
    strip = Image.new("RGBA", (w, h * 4), (0, 0, 0, 0))
    for k, dirs in enumerate(art.MODE_DIRECTIONS):
        strip.paste(toggle_patch(name, 1 if dirs[side] > 0 else 0), (0, k * h))
    return strip


LED_RGB = {"Pause": (252, 205, 100), "Engage": (236, 52, 66)}


def led_box(name):
    cx, cy = ANCH["leds"][name]
    s = 18
    return int(round(cx - s / 2)), int(round(cy - s / 2)), s, s


def led_strip(name):
    """Two frames: dark (nothing: the plate's own lens shows), lit. led_glow.py paints the halo afterwards."""
    x, y, s, _ = led_box(name)
    cx, cy = ANCH["leds"][name]
    big = s * SS
    r = ANCH["led_r"] * SS * 0.96
    c = ((cx - x) * SS, (cy - y) * SS)
    on = LED_RGB[name]
    lit = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(lit)
    d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=rgba(mix(on, (40, 10, 10), 0.28)))
    ir = r * 0.70
    d.ellipse([c[0] - ir, c[1] - ir, c[0] + ir, c[1] + ir], fill=rgba(on))
    d.ellipse([c[0] - ir * 0.5, c[1] - ir * 0.55, c[0] + ir * 0.35, c[1] + ir * 0.05], fill=rgba(mix(on, (255, 255, 255), 0.7)))
    out = Image.new("RGBA", (s, s * 2), (0, 0, 0, 0))
    out.paste(downsample(lit, s, s), (0, s))
    return out


def fs_box(name):
    f = ANCH["footswitches"][name]
    x0, x1 = int(f["left"][0]) - 2, int(f["right"][0]) + 3
    y0, y1 = int(f["top"][1]) - 2, int(f["bottom"][1]) + 3
    return x0, y0, x1 - x0, y1 - y0


# ------------------------------------------------------------------------------------------------------------------
# Deck hardware
# ------------------------------------------------------------------------------------------------------------------
STATE = {"Pause": ("HOLD", "RUN"), "Xpd": ("POLES", "ACTION"), "Engage": ("ENGAGED", "BYPASSED"),
         "Sync": ("MPC", "FREE"), "Exp On": ("PLUGGED", "OUT")}
STOMPS = ("Pause", "Engage")


def file_key(p):
    return p.lower().replace(" ", "")


def switch_img(param, on, ch, name_y, val_y):
    """A deck switch cell: the hardware seen from above, its state printed in a value slot under the printed name."""
    im = Image.new("RGBA", (CELL_W, ch), (0, 0, 0, 0))
    room = name_y - 6
    if param in STOMPS:
        s = min(80, room - 2)
        im.alpha_composite(stomp(s, pressed=on), ((CELL_W - s) // 2, 2))
    else:
        s = min(64, room - 4)
        big = s * SS
        im.alpha_composite(downsample(toggle_disc(big, big / 2, 1 if on else -1, vertical=False), s, s), ((CELL_W - s) // 2, 4))
    im.alpha_composite(value_slot(VAL_W, VAL_H), ((CELL_W - VAL_W) // 2, val_y))
    p = Print(CELL_W, ch)
    word = STATE[param][0 if on else 1]
    col = (255, 96, 80) if (on and param == "Engage") else ((252, 205, 100) if (on and param == "Pause") else (VALUE if on else SILVER_DIM))
    p.text((CELL_W / 2, val_y + VAL_H / 2), word, 17, col, track=1.4, path=FONT_SEMI)
    im.alpha_composite(p.flat())
    return im


def mode_deck_strip(ch, name_y, val_y):
    """The deck's Mode cell, four frames: the two toggles as the pedal's pair, the mode named in the value slot."""
    strip = Image.new("RGBA", (CELL_W, ch * 4), (0, 0, 0, 0))
    room = name_y - 6
    s = min(58, room - 4)
    for k, dirs in enumerate(art.MODE_DIRECTIONS):
        im = Image.new("RGBA", (CELL_W, ch), (0, 0, 0, 0))
        big = s * SS
        gap = 10
        x0 = (CELL_W - 2 * s - gap) // 2
        for i, dr in enumerate(dirs):
            im.alpha_composite(downsample(toggle_disc(big, big / 2, dr, vertical=False), s, s), (x0 + i * (s + gap), 4))
        im.alpha_composite(value_slot(VAL_W, VAL_H), ((CELL_W - VAL_W) // 2, val_y))
        p = Print(CELL_W, ch)
        p.text((CELL_W / 2, val_y + VAL_H / 2), MODE_TEXT[k], 17, MODE_LIGHT[k], track=1.4, path=FONT_SEMI)
        im.alpha_composite(p.flat())
        strip.paste(im, (0, k * ch))
    return strip


# ------------------------------------------------------------------------------------------------------------------
# Layout table: every live control, shared by TUI.json and the previews
# ------------------------------------------------------------------------------------------------------------------
FACE_COLS = [["Action", "Mode", "Pause"], ["Volume", "Mix", "Xpd"], ["Feedback"], ["Poles", "Engage"]]
SECRET_COLS = [["Shape", "Screech", "Attack", "Spread"], ["Expression", "Sync", "Exp On"]]
MIDI_COLS = [["Expression", "Sync", "Exp On"]]
P_TITLES = ("SWEEP", "LEVEL", "FEEDBACK", "POLES")
S_TITLES = ("SWEEP SHAPE", "CONTROL INPUT")
NAMES = {"Volume": "VOLUME", "Action": "ACTION", "Mix": "MIX", "Feedback": "FEEDBACK", "Poles": "POLES", "Mode": "MODE",
         "Xpd": "TARGET", "Pause": "PAUSE", "Engage": "ENGAGE", "Shape": "SHAPE", "Screech": "SCREECH", "Attack": "ATTACK",
         "Spread": "SPREAD", "Expression": "EXPRESSION", "Exp On": "EXP JACK", "Sync": "SYNC"}


def col_x(c):
    return COL_X0 + c * COL_PITCH + QPAD + (COL_PITCH - 10 - 2 * QPAD - CELL_W) // 2


def face_widgets():
    wg = []
    x0, y0, w, h = ANCH["toggles"]["Xpd"]["patch"]                      # patches first: they sit under the knob pointers
    wg.append(dict(kind="button", param="Xpd", x=x0, y=y0, cw=w, ch=h, on="tog_xpd_on.png", off="tog_xpd_off.png", tag="toggle"))
    for side, name in ((0, "ModeL"), (1, "ModeR")):
        x0, y0, w, h = ANCH["toggles"][name]["patch"]
        wg.append(dict(kind="lever", param="Mode", x=x0, y=y0, cw=w, ch=h, strip="tog_mode%s.png" % "lr"[side], frames=4,
                       tag="mode " + "lr"[side]))
    for p in ("Volume", "Action", "Mix", "Feedback", "Poles"):
        x, y = face_origin(p)
        wg.append(dict(kind="face", param=p, x=x, y=y, cw=FACE_S, ch=FACE_S, strip="face_%s.png" % p.lower()))
    for p in ("Pause", "Engage"):
        x, y, w, h = led_box(p)
        wg.append(dict(kind="led", param=p, x=x, y=y, cw=w, ch=h, strip="led_%s.png" % p.lower(), frames=2, tag="lamp"))
    for p in ("Pause", "Engage"):
        x, y, w, h = fs_box(p)
        wg.append(dict(kind="button", param=p, x=x, y=y, cw=w, ch=h, on="stomp_clear_%s.png" % p.lower(),
                       off="stomp_clear_%s.png" % p.lower(), tag="footswitch"))
    return wg


def deck_widgets(cols, small):
    rows, cell_h, knob, name_y, val_y = (O_ROWS, O_CELL_H, O_KNOB, O_NAME_Y, O_VAL_Y) if small else \
        (P_ROWS, P_CELL_H, P_KNOB, P_NAME_Y, P_VAL_Y)
    wg = []
    for c, params in enumerate(cols):
        for r, p in enumerate(params):
            x, y = col_x(c), rows[r]
            sfx = "s" if small else ""
            if p == "Mode":
                wg.append(dict(kind="lever", param=p, x=x, y=y, cw=CELL_W, ch=cell_h, strip="deck_mode%s.png" % sfx, frames=4,
                               tag="deck", col=c, name_y=name_y))
            elif p in STATE:
                wg.append(dict(kind="button", param=p, x=x, y=y, cw=CELL_W, ch=cell_h, on="deck_%s%s_on.png" % (file_key(p), sfx),
                               off="deck_%s%s_off.png" % (file_key(p), sfx), tag="deck", col=c, name_y=name_y))
            else:
                wg.append(dict(kind="knob", param=p, x=x, y=y, cw=CELL_W, ch=cell_h, kx=(CELL_W - knob) // 2, ky=4 if not small else 2,
                               size=knob, strip="knob_out.png" if small else "knob_deck.png", val_y=val_y, name_y=name_y, col=c))
    return wg


def column_rects(deck):
    rects = []
    for c in sorted({wd["col"] for wd in deck}):
        boxes = [(wd["x"], wd["y"], wd["cw"], wd["ch"]) for wd in deck if wd["col"] == c]
        l = min(b[0] for b in boxes) - QPAD
        t = min(b[1] for b in boxes) - QPAD
        r = max(b[0] + b[2] for b in boxes) + QPAD
        btm = max(b[1] + b[3] for b in boxes) + QPAD
        rects.append("%d %d %d %d" % (l, t, r - l, btm - t))
    return rects


PAGES = [("PEDAL", 0, FACE_COLS, False), ("SECRET", 1, SECRET_COLS, True), ("MIDI", 2, MIDI_COLS, False)]


def deck_cols(name):
    for n, fk, cols, small in PAGES:
        if n == name:
            return cols


def page_deck(name):
    for n, fk, cols, small in PAGES:
        if n == name:
            return deck_widgets(cols, small)


# ------------------------------------------------------------------------------------------------------------------
# The pages
# ------------------------------------------------------------------------------------------------------------------
SECRET_CARD = (PX + 384, PY + 22, PW - 406, PH - 44)
MIDI_CARD = (PX + 222, PY + 22, PW - 244, PH - 44)
CC_TABLE = [(7, "Volume"), (14, "Action"), (15, "Mix"), (16, "Feedback"), (17, "Poles"), (18, "Mode"), (19, "Exp target"),
            (20, "Pause"), (21, "Shape"), (22, "Screech"), (23, "Attack"), (51, "Sync"), (100, "Expression"), (102, "Engage")]
SECRET_LINES = [("H", "SECRET MENU"), ("T", "On the real pedal these sit behind"), ("T", "the footswitches. Here, a page."),
                ("G", ""), ("H2", "SWEEP"),
                ("R", ("SHAPE", "the LFO waveform")), ("R", ("SCREECH", "the top of the sweep")),
                ("R", ("ATTACK", "how fast envelopes rise")), ("R", ("SPREAD", "right side lags the left")),
                ("G", ""), ("H2", "CONTROL INPUT"),
                ("R", ("EXPRESSION", "the pedal's position")), ("R", ("SYNC", "FREE or the MPC clock")),
                ("R", ("EXP JACK", "OUT or PLUGGED in")),
                ("G", ""), ("T", "Standard runs the LFO, Manual parks it,"), ("T", "Envelope up and down follow the input.")]


def card_print(p, card, lines):
    x0, y0, cw, ch = card
    y = y0 + 34
    for kind, t in lines:
        if kind == "H":
            p.text((x0 + 22, y), t, 21, INK, track=1.2, anchor="lm", path=FONT_ARCHIVO)
            y += 30
        elif kind == "H2":
            p.text((x0 + 22, y), t, 16, (176, 24, 22), track=1.8, anchor="lm", path=FONT_ARCHIVO)
            p.line([(x0 + 22 + len(t) * 13 + 14, y), (x0 + cw - 22, y)], width=1.2, fill=INK)
            y += 26
        elif kind == "R":
            a, b = t
            p.text((x0 + 22, y), a, 16, INK, track=0.6, anchor="lm", path=FONT_SEMI)
            p.text((x0 + 118, y), b, 16, INK, track=0.3, anchor="lm", path=FONT_MED)
            y += 23
        elif kind == "T":
            p.text((x0 + 22, y), t, 16, INK, track=0.3, anchor="lm", path=FONT_MED)
            y += 23
        else:
            y += 10


def midi_print(p):
    x0, y0, cw, ch = MIDI_CARD
    p.text((x0 + 22, y0 + 34), "MIDI CONTROL CHANGES", 21, INK, track=1.2, anchor="lm", path=FONT_ARCHIVO)
    p.line([(x0 + 22, y0 + 56), (x0 + cw - 22, y0 + 56)], width=1.2, fill=INK)
    for i, (cc, name) in enumerate(CC_TABLE):
        col, row = divmod(i, 7)
        x = x0 + 22 + col * 252
        y = y0 + 90 + row * 44
        p.text((x, y), "CC %d" % cc, 16, (176, 24, 22), track=1.0, anchor="lm", path=FONT_ARCHIVO)
        p.text((x + 84, y), name, 19, INK, track=0.4, anchor="lm", path=FONT_MED)
        p.line([(x, y + 20), (x + 224, y + 20)], width=1.0, fill=(120, 122, 126))
    p.text((x0 + 22, y0 + ch - 36), "Assign these CCs in your host.", 17, INK, track=0.3, anchor="lm", path=FONT_MED)


def desk():
    """Behind everything: the butcher-block desk, lit like the pedal (tools/chassis/desk.png, render_pedal.py --desk)."""
    im = Image.open(os.path.join(CHASSIS, "desk.png")).convert("RGBA")
    if im.size != (W, HT):
        raise ValueError("tools/chassis/desk.png must be %dx%d" % (W, HT))
    return im


def lay_panel(im, pan, x, y):
    """Lay the deck on the desk: a tight contact shadow and a wider soft one, thrown right and down like the pedal's."""
    a = pan.getchannel("A")
    for dx, dy, blur, alpha in ((2, 3, 2.5, 150), (7, 10, 13, 115)):
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        sh.paste((18, 10, 4, alpha), (x + dx, y + dy), a)
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    im.alpha_composite(pan, (x, y))


def draw_page(name):
    plate = Image.open(os.path.join(CHASSIS, "pedal.png")).convert("RGBA")
    if plate.size != (W, HT):
        raise ValueError("tools/chassis/pedal.png must be %dx%d" % (W, HT))
    im = desk()
    im.alpha_composite(plate)                    # before the deck: its shadow must not dim the deck's labels
    lay_panel(im, deck_panel(PW, PH), PX, PY)
    sc = screw(14)
    for sx, sy in ((PX + 20, PY + 20), (PX + PW - 20, PY + 20), (PX + 20, PY + PH - 20), (PX + PW - 20, PY + PH - 20)):
        im.alpha_composite(sc, (sx - 7, sy - 7))
    card = {"SECRET": SECRET_CARD, "MIDI": MIDI_CARD}.get(name)
    if card:
        x0, y0, cw, ch = card
        sh = Image.new("RGBA", (W, HT), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([x0 + 3, y0 + 6, x0 + cw + 3, y0 + ch + 6], radius=10, fill=(0, 0, 0, 150))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
        im.alpha_composite(alu_card(cw, ch), (x0, y0))
    deck = page_deck(name)
    p = Print(W, HT)
    for wd in deck:
        if wd["kind"] == "knob":
            im.alpha_composite(value_slot(VAL_W, VAL_H), (wd["x"] + (CELL_W - VAL_W) // 2, wd["y"] + wd["val_y"]))
        p.text((wd["x"] + CELL_W / 2, wd["y"] + wd["name_y"]), NAMES[wd["param"]], 16, SILVER, track=1.6, path=FONT_ARCHIVO)
    title = {"PEDAL": "THE PEDAL", "SECRET": "SECRET MENU", "MIDI": "MIDI"}[name]
    # SECRET and MIDI have narrow heads: smaller lettering so the title and the Q-Link note do not run into each other
    p.text((COL_X0 + 16, PY + 34), title, 22 if name == "SECRET" else 26, SILVER, track=1.5 if name == "SECRET" else 2.0,
           anchor="lm", path=FONT_ARCHIVO)
    ncols = len(deck_cols(name))
    right = PX + 210 if name == "MIDI" else COL_X0 + ncols * COL_PITCH - 22
    p.text((right, PY + 36), "Q-LINK COLUMNS", 13 if name == "MIDI" else 15, SILVER_DIM, track=1.0 if name == "MIDI" else 1.8,
           anchor="rm", path=FONT_SEMI)
    p.line([(COL_X0 + 8, PY + 50), (right, PY + 50)], width=1.2, fill=SILVER_DIM)
    if name == "PEDAL":
        for c, t in enumerate(P_TITLES):
            p.text((col_x(c) + CELL_W / 2, PY + 63), t, 15, RED, track=1.8, path=FONT_SEMI)
        cx = col_x(2) + CELL_W / 2
        for i, t in enumerate(("THE LEFT LAMP", "IS PAUSE: THE", "SWEEP IS HELD.", "THE RIGHT LAMP", "IS ENGAGE: THE", "PEDAL IS ON.", "",
                               "MODE IS THE", "TWO TOGGLES:", "FOUR WAYS TO", "SWEEP.")):
            if t:
                p.text((cx, P_ROWS[1] + 27 + i * 22), t, 15, SILVER_DIM, track=0.9, path=FONT_SEMI)
    elif name == "SECRET":
        for c, t in enumerate(S_TITLES):
            p.text((col_x(c) + CELL_W / 2, PY + 63), t, 15, RED, track=1.8, path=FONT_SEMI)
        card_print(p, SECRET_CARD, SECRET_LINES)
    else:
        p.text((col_x(0) + CELL_W / 2, PY + 63), "CONTROL INPUT", 15, RED, track=1.8, path=FONT_SEMI)
        midi_print(p)
    if name != "SECRET":
        p.text((COL_X0 + 16, PY + PH - 29), "GREASYCRATEZ", 15, SILVER_DIM, track=2.6, anchor="lm", path=FONT_SEMI)
    im.alpha_composite(p.flat())
    return im


# ------------------------------------------------------------------------------------------------------------------
# TUI
# ------------------------------------------------------------------------------------------------------------------
GOLD = (226, 183, 95)


def knob_cell_name(wd):
    return "deck_%s_%d_%d" % (wd["strip"].split(".")[0], wd["ch"], wd["val_y"])


def knob_cell_def(wd):
    w, h = wd["cw"], wd["ch"]
    children = [focus_child(w, h, GOLD),
                entry("knob", "Knob", knob_filmstrip_data(wd["strip"], 127), "%d %d %d %d" % (wd["kx"], wd["ky"], wd["size"], wd["size"]),
                      "No", "Show", "Always"),
                entry("value", "Label", label("Value", argb(VALUE), 18.0), "%d %d %d %d" % ((w - VAL_W) // 2, wd["val_y"] - 1, VAL_W, VAL_H),
                      "No", "Show", "Always")]
    return component_definition(acts("knob overlay"), children, "00000000")


def face_def(wd):
    """A live knob on the pedal itself: the pointer film strip only (its value shows on the deck)."""
    w, h = wd["cw"], wd["ch"]
    children = [focus_child(w, h, GOLD),
                entry("knob", "Knob", knob_filmstrip_data(wd["strip"], 127), "0 0 %d %d" % (w, h), "No", "Show", "Always")]
    return component_definition(acts("knob overlay"), children, "00000000")


def lever_def(wd):
    w, h = wd["cw"], wd["ch"]
    children = [focus_child(w, h, GOLD),
                entry("lever", "Knob", knob_filmstrip_data(wd["strip"], wd["frames"], drag="Horizontal"), "0 0 %d %d" % (w, h),
                      "No", "Show", "Always")]
    return component_definition(acts("menu overlay"), children, "00000000")


def cell_name(wd):
    if wd["kind"] == "face":
        return "face_%s" % wd["strip"].split(".")[0]
    if wd["kind"] == "lever":
        return "lever_%s_%d" % (wd["strip"].split(".")[0], wd["ch"])
    return knob_cell_name(wd)


def children_for(widgets, cell_defs):
    ch = []
    for wd in widgets:
        p = wd["param"]
        remap = [("Data", H(p))]
        bounds = "%d %d %d %d" % (wd["x"], wd["y"], wd["cw"], wd["ch"])
        k = wd["kind"]
        if k == "button":
            ch.append(entry("%s %s" % (p, wd["tag"]), "Button", button_data(wd["on"], wd["off"], 1, 1), bounds, "No", "Hide", "Always",
                            remap=remap))
        elif k == "led":
            strip = obj(("version", 2), ("imageType", "FilmStrip"), ("colour", "0"), ("image", wd["strip"]),
                        ("numFrames", wd["frames"]), ("handleName", "Data"))
            ch.append(entry("%s %s" % (p, wd["tag"]), "Image", strip, bounds, "No", "Hide", "Always", remap=remap))
        else:
            name = cell_name(wd)
            if name not in cell_defs:
                cell_defs[name] = {"knob": knob_cell_def, "face": face_def, "lever": lever_def}[k](wd)
            label_ = p + {"face": " pedal", "lever": " " + wd.get("tag", ""), "knob": ""}[k]
            ch.append(entry(label_, name, obj(("version", 1), ("handleName", "Data")), bounds, "Yes", "Hide", "Always", remap=remap))
    return ch


def build_tui():
    cell_defs = {}
    bgc = "ff101012"
    tabs = []
    for name, fk, cols, small in PAGES:
        deck = deck_widgets(cols, small)
        ch = children_for(face_widgets() + deck, cell_defs)
        tabs.append(obj(("version", 1), ("tabName", name), ("fnKeyIndex", fk), ("fnKeySubIndex", 0),
                        ("componentDefinition", component_definition([], ch, "ff5e4330", bg_image="bg_%s.png" % name.lower())),
                        ("qlinkBoundsData", column_rects(deck))))
    defs = list(cell_defs.items())
    defs.append(("knob overlay", overlay_component("KnobOverlay", knob_overlay_data(False), bgc)))
    defs.append(("menu overlay", overlay_component("MenuOverlay", menu_overlay_data(), bgc)))
    bdefs, bchildren, brects = bent_board.tui_page(bent_spec.SPEC, H)
    defs.extend(bdefs.items())
    tabs.append(obj(("version", 1), ("tabName", "BENT"), ("fnKeyIndex", 3), ("fnKeySubIndex", 0),
                    ("componentDefinition", component_definition([], bchildren, bgc, bg_image="bg_bent.png")),
                    ("qlinkBoundsData", brects)))
    replacements = []
    for n, chs in CHOICES.items():
        replacements.append(obj(("key", H(n)), ("value", list(chs))))
    for n, chs in BOOLS.items():
        replacements.append(obj(("key", H(n)), ("value", list(chs))))
    page = obj(("version", 1),
               ("componentDefinitions", obj(("version", 2), ("importFiles", []),
                                            ("localComponentDefinitions", [obj(("key", k), ("value", v)) for k, v in defs]))),
               ("replacementStrings", replacements),
               ("info", obj(("version", 1), ("type", "CompleteDescription"))),
               ("tabs", tabs))
    return obj(("pageData", page))


def qmap(cols):
    m = {}
    for c, params in enumerate(cols):
        for r, p in enumerate(params):
            m[13 + c - 4 * r] = P[p]
    return Obj(("Q-Link %d" % q, m.get(q, -1)) for q in range(1, 17))


def build_qlinks():
    QL = {"PEDAL": [["Action", "Mode", "Pause"], ["Volume", "Mix", "Xpd"], ["Feedback"], ["Poles", "Engage"]],
          "SECRET": [["Shape", "Screech", "Attack", "Spread"], ["Expression", "Sync", "Exp On"]],
          "MIDI": [["Expression", "Sync", "Exp On"]]}
    entries = []
    for i, name in enumerate(("PEDAL", "SECRET", "MIDI")):
        entries.append(obj(("Tab", i + 1), ("SubTab", 1), ("Bank Direction", "Column"), ("Q-Links", qmap(QL[name]))))
    entries.append(obj(("Tab", 4), ("SubTab", 1), ("Bank Direction", "Column"),
                       ("Q-Links", qmap(bent_spec.qlink_columns(bent_spec.SPEC)))))
    prog = qmap([["Volume", "Action", "Mix", "Feedback"],
                 ["Poles", "Mode", "Xpd", "Engage"],
                 ["Shape", "Screech", "Attack", "Spread"],
                 ["Expression", "Pause", "Sync", "Exp On"]])
    return obj(("version", 4), ("info", obj(("version", 1), ("type", "CompleteDescription"))),
               ("Screen Mode Q-Links", obj(("version", 4), ("map", entries))),
               ("Program Mode Q-Links", prog))


def check_params(path):
    with open(path, encoding="utf-8") as f:
        params = json.load(f)["params"]
    names = [p["name"] for p in params]
    if names != PARAMS:
        sys.exit("make_skin: parameters differ: %s" % list(zip(names, PARAMS)))
    for p in params:
        n = p["name"]
        if n in CHOICES and p.get("choices") and p["choices"] != CHOICES[n]:
            sys.exit("make_skin: choices of %s differ" % n)
    return {p["name"]: p for p in params}


# ------------------------------------------------------------------------------------------------------------------
# Previews: the defaults the plugin reports (build/params.json)
# ------------------------------------------------------------------------------------------------------------------
def render_preview(bg, widgets, assets, params, qrects=()):
    im = bg.copy()
    d = ImageDraw.Draw(im, "RGBA")
    vf = font(FONT_SEMI, 18)
    for wd in widgets:
        p, k = wd["param"], wd["kind"]
        v = float(params[p]["default"])
        if k == "face":
            im.alpha_composite(frame(assets[wd["strip"]], int(round(v * 126)), 127), (wd["x"], wd["y"]))
        elif k == "knob":
            im.alpha_composite(frame(assets[wd["strip"]], int(round(v * 126)), 127), (wd["x"] + wd["kx"], wd["y"] + wd["ky"]))
            tracked(d, (wd["x"] + wd["cw"] / 2.0, wd["y"] + wd["val_y"] + VAL_H / 2.0), params[p]["display"], vf, rgba(VALUE), track=0.3)
        elif k == "lever":
            n = wd["frames"]
            im.alpha_composite(frame(assets[wd["strip"]], int(round(v * (n - 1))), n), (wd["x"], wd["y"]))
        elif k == "led":
            im.alpha_composite(frame(assets[wd["strip"]], int(round(v)), 2), (wd["x"], wd["y"]))
        else:
            im.alpha_composite(assets[wd["on"] if v >= 0.5 else wd["off"]], (wd["x"], wd["y"]))
    for qr in qrects:
        x, y, w, h = map(int, qr.split())
        d.rounded_rectangle([x, y, x + w, y + h], radius=10, outline=(255, 162, 26, 255), width=3)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("params")
    ap.add_argument("out")
    ap.add_argument("--preview")
    a = ap.parse_args()
    params = check_params(a.params)
    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    os.makedirs(a.out)
    assets = {}

    def save(name, im):
        assets[name] = im
        im.save(os.path.join(a.out, name), optimize=True)

    for p in ("Volume", "Action", "Mix", "Feedback", "Poles"):
        save("face_%s.png" % p.lower(), face_pointer_strip(p))
    save("tog_xpd_off.png", toggle_patch("Xpd", 0))
    save("tog_xpd_on.png", toggle_patch("Xpd", 1))
    save("tog_model.png", mode_patch_strip(0))
    save("tog_moder.png", mode_patch_strip(1))
    for p in STOMPS:
        save("led_%s.png" % p.lower(), led_strip(p))
        x, y, w, h = fs_box(p)
        save("stomp_clear_%s.png" % p.lower(), Image.new("RGBA", (w, h), (0, 0, 0, 0)))
    save("knob_deck.png", knob_strip(P_KNOB, KNOB_BASE, KNOB_LIT))
    save("knob_out.png", knob_strip(O_KNOB, KNOB_BASE, KNOB_LIT))
    for p in ("Pause", "Xpd", "Engage", "Sync", "Exp On"):
        for st in (True, False):
            save("deck_%s_%s.png" % (file_key(p), "on" if st else "off"), switch_img(p, st, P_CELL_H, P_NAME_Y, P_VAL_Y))
    for p in ("Sync", "Exp On"):
        for st in (True, False):
            save("deck_%ss_%s.png" % (file_key(p), "on" if st else "off"), switch_img(p, st, O_CELL_H, O_NAME_Y, O_VAL_Y))
    save("deck_mode.png", mode_deck_strip(P_CELL_H, P_NAME_Y, P_VAL_Y))
    backgrounds = {}
    for name, _, _, _ in PAGES:
        backgrounds[name] = draw_page(name)
        backgrounds[name].convert("RGB").save(os.path.join(a.out, "bg_%s.png" % name.lower()), optimize=True)
    bg_bent = bent_board.render_page(bent_spec.SPEC)
    bg_bent.save(os.path.join(a.out, "bg_bent.png"), optimize=True)
    for n, im in bent_board.make_assets(bent_spec.SPEC).items():
        save(n, im)
    with open(os.path.join(a.out, "TUI.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(build_tui()) + "\n")
    with open(os.path.join(a.out, "Q-Links.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(build_qlinks()) + "\n")
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        for name, fk, cols, small in PAGES:
            deck = deck_widgets(cols, small)
            for suffix, rects in (("", column_rects(deck)), (" (clean)", [])):
                render_preview(backgrounds[name], face_widgets() + deck, assets, params, rects).convert("RGB").save(
                    os.path.join(a.preview, "Hauntz - " + name + suffix + ".png"))
        values = {n: (p["default"], p["display"]) for n, p in params.items()}
        board = bent_board.page_with_widgets(bg_bent, bent_spec.SPEC, assets, values).convert("RGB")
        board.save(os.path.join(a.preview, "Hauntz - BENT (clean).png"))
        for rect in bent_board.qlink_rects():
            x, y, w, h = map(int, rect.split())
            ImageDraw.Draw(board).rounded_rectangle((x, y, x + w, y + h), 8, outline=(255, 162, 26), width=3)
        board.save(os.path.join(a.preview, "Hauntz - BENT.png"))
    total = sum(os.path.getsize(os.path.join(a.out, n)) for n in os.listdir(a.out))
    print("make_skin: %d files, %.1f KB" % (len(os.listdir(a.out)), total / 1024))


if __name__ == "__main__":
    main()
