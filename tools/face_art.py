"""Original silver enclosure, control hardware and printed operating cards for Hauntz."""

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import gc_mark

FONT_DIR = Path(__file__).parent / "fonts"
SANS = "BarlowSemiCondensed-SemiBold.ttf"
MED = "BarlowSemiCondensed-Medium.ttf"
SCRIPT = "SedgwickAve-Regular.ttf"
TYPE = "Montserrat-VF.ttf"
INK = (29, 32, 34)
PAPER = (232, 226, 204)
GOLD = (226, 183, 95)
GRAPH = (33, 52, 53)
MUTED = (91, 91, 78)
MODE_NAMES = ["Standard", "Manual", "Envelope up", "Envelope down"]
MODE_DIRECTIONS = [(1, 1), (1, -1), (-1, -1), (-1, 1)]
MODE_INKS = [(29, 91, 96), (100, 68, 20), (119, 46, 54), (77, 55, 108)]


def text(d, xy, value, size, color=INK, face=SANS, anchor="lm", **kwargs):
    f = ImageFont.truetype(str(FONT_DIR / face), size)
    if face == TYPE:
        f.set_variation_by_axes([570])
    d.text(xy, value, font=f, fill=color, anchor=anchor, **kwargs)


def spark(d, x, y, r, fill):
    d.polygon(
        [
            (x, y - r),
            (x + r * 0.13, y - r * 0.14),
            (x + r * 0.72, y),
            (x + r * 0.13, y + r * 0.13),
            (x, y + r),
            (x - r * 0.13, y + r * 0.13),
            (x - r * 0.72, y),
            (x - r * 0.13, y - r * 0.14),
        ],
        fill=fill,
    )


def knob_strip(size, frames=127):
    """Ten-lobed phenolic body, recessed skirt and pointer. The light stays fixed."""
    k = 3
    n = size * k
    y, x = np.mgrid[:n, :n]
    u, v = (x - n * 0.47) / (n * 0.46), (y - n * 0.45) / (n * 0.46)
    r = np.hypot(u, v)
    a = np.arctan2(v, u)
    light = np.cos(a + 2.25)

    def layer(luma, mask, tint=(0, 0, 0)):
        rgb = np.clip(luma[..., None] + np.asarray(tint), 0, 255).astype("uint8")
        return Image.fromarray(np.dstack([rgb, mask.astype("uint8") * 255]))

    shadow = Image.new("RGBA", (n, n))
    ImageDraw.Draw(shadow).ellipse(
        (n * 0.07, n * 0.12, n * 0.96, n * 0.96), fill=(14, 16, 19, 165)
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(1.9 * k))
    metal = 117 + 68 * np.cos(2 * a - 0.7) + 39 * light + 24 * np.cos(r * 70)
    shadow.alpha_composite(layer(metal, r < 0.98, (1, 3, 5)))
    strip = Image.new("RGBA", (size, size * frames))
    for i in range(frames):
        angle = math.radians(-230 + 280 * i / (frames - 1))
        ridge = np.cos(10 * (a - angle))
        outer = 0.83 + 0.045 * ridge
        bevel = np.clip((r - 0.63) / 0.18, 0, 1)
        luma = 24 + 12 * (1 - r) + bevel * (13 + 23 * light + 12 * ridge) + 6 * light
        luma += 18 * np.exp(-(((r - 0.75) / 0.025) ** 2)) * np.maximum(0, light)
        luma += 12 * np.exp(-((u + 0.23) ** 2 + (v + 0.35) ** 2) / 0.28)
        frame = shadow.copy()
        frame.alpha_composite(layer(luma, r < outer, (0, 1, 4)))
        d = ImageDraw.Draw(frame)

        def pt(radius):
            return (
                n * 0.47 + math.cos(angle) * radius * n * 0.46,
                n * 0.45 + math.sin(angle) * radius * n * 0.46,
            )

        d.line([pt(0.13), pt(0.80)], fill=(238, 236, 217), width=3 * k)
        strip.paste(frame.resize((size, size), Image.Resampling.LANCZOS), (0, i * size))
    return strip


def hardware(w, h, kind, direction=1, pressed=False):
    """Machined rings with a reflected horizon, a hex retaining nut and a cast shadow."""
    k = 3
    n, m = w * k, h * k
    im = Image.new("RGBA", (n, m))
    y, x = np.mgrid[:m, :n]
    cx, cy = n * 0.48, m * 0.47
    radius = min(n, m) * (0.45 if kind == "foot" else 0.34)
    u, v = (x - cx) / radius, (y - cy) / radius
    r = np.hypot(u, v)
    a = np.arctan2(v, u)
    sh = Image.new("RGBA", im.size)
    ImageDraw.Draw(sh).ellipse(
        (
            cx - radius + k,
            cy - radius + 3 * k,
            cx + radius + 3 * k,
            cy + radius + 4 * k,
        ),
        fill=(13, 19, 21, 145),
    )
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2 * k)))

    def metal(mask, luma):
        value = np.broadcast_to(luma, r.shape)
        rgb = np.clip(value[..., None] + np.array([4, 4, 2]), 0, 255).astype("uint8")
        im.alpha_composite(
            Image.fromarray(np.dstack((rgb, mask.astype("uint8") * 255)))
        )

    chrome = 139 + 66 * np.cos(2 * a + 0.5) + 33 * np.cos(4 * a + 1)
    metal(r < 1, chrome + 22 * np.cos(r * 92))
    nut = 0.86 / np.cos((a + math.pi / 6) % (math.pi / 3) - math.pi / 6)
    metal(r < nut, chrome + 23 * np.sign(np.cos(3 * a)))
    metal(r < 0.76, chrome - 48)
    metal(r < 0.68, chrome + 33)
    if kind == "foot":
        edge = 0.55 if pressed else 0.60
        metal(r < edge + 0.05, 62 + 47 * np.cos(a + 2.2))
        metal(
            r < edge, 161 - 31 * v + 18 * np.cos(1.7 * a) * r + 14 * np.cos(r * 127) * r
        )
    else:
        metal(r < 0.52, 25 + 18 * np.cos(a))
        d = ImageDraw.Draw(im)
        tip = (cx + direction * radius * 0.47, cy - radius * 0.20)
        d.line([(cx, cy + 2 * k), tip], fill=(69, 65, 63), width=10 * k)
        d.line([(cx, cy), tip], fill=(198, 199, 194), width=8 * k)
        tx, ty = tip
        tr = radius * 0.26
        dist = np.hypot(x - tx, y - ty) / tr
        metal(dist < 1, 188 - 70 * (y - ty) / tr - 47 * dist + 23 * np.cos(a))
        d.ellipse(
            (tx - tr * 0.52, ty - tr * 0.70, tx + tr * 0.13, ty - tr * 0.32),
            fill=(249, 248, 237),
        )
    return im.resize((w, h), Image.Resampling.LANCZOS)


def lever_strip(directions):
    strip = Image.new("RGBA", (84, 70 * len(directions)))
    for i, direction in enumerate(directions):
        strip.paste(hardware(84, 70, "lever", direction), (0, 70 * i))
    return strip


def stomp(size, pressed, caption):
    im = Image.new("RGBA", (size, size + 22))
    im.alpha_composite(hardware(size, size, "foot", pressed=pressed))
    text(ImageDraw.Draw(im), (size / 2, size + 8), caption.upper(), 17, anchor="mm")
    return im


def ghost(im, pos, width):
    """An original ink ghost lifting off a curled strip of fanfold paper."""
    k = 3
    tile = Image.new("RGBA", (160 * k, 100 * k))
    d = ImageDraw.Draw(tile)

    def poly(points, fill):
        d.polygon([(round(x * k), round(y * k)) for x, y in points], fill=fill)

    def curve(p0, p1, p2, p3):
        points = []
        for t in np.linspace(0, 1, 32):
            points.append(
                tuple(
                    (1 - t) ** 3 * p0[i]
                    + 3 * (1 - t) ** 2 * t * p1[i]
                    + 3 * (1 - t) * t * t * p2[i]
                    + t**3 * p3[i]
                    for i in (0, 1)
                )
            )
        return points

    body = curve((13, 66), (57, 78), (49, 20), (82, 14)) + curve(
        (82, 14), (108, 4), (124, 22), (123, 43)
    )
    body += curve((123, 43), (123, 50), (130, 54), (146, 51)) + curve(
        (146, 51), (135, 67), (117, 65), (109, 60)
    )
    body += curve((109, 60), (100, 84), (83, 87), (70, 74)) + curve(
        (70, 74), (58, 87), (31, 87), (13, 66)
    )
    poly(body, INK)
    for j in range(4):
        points = curve(
            (18 + 4 * j, 69 + 2 * j),
            (57, 78 + 2 * j),
            (56, 36 + 5 * j),
            (75, 23 + 4 * j),
        )
        d.line([(x * k, y * k) for x, y in points], fill=GOLD, width=2 * k)
    for x, y in [(93, 30), (106, 29)]:
        d.ellipse((x * k, y * k, (x + 5) * k, (y + 12) * k), fill=PAPER)
    spark(d, 137 * k, 20 * k, 10 * k, GOLD)
    spark(d, 38 * k, 42 * k, 7 * k, INK)
    im.alpha_composite(
        tile.resize((width, round(width * 100 / 160)), Image.Resampling.LANCZOS), pos
    )


def base():
    return Image.new("RGBA", (1280, 628), (31, 36, 37, 255))


def enclosure(im, controls, knob_size, name_h, pill_w, val_h):
    x, y, w, h = 40, 32, 513, 576
    rng = np.random.default_rng(76)
    yy, xx = np.mgrid[0:h, 0:w]
    grain = rng.normal(0, 2.5, (h, w))
    value = (
        171
        + 13 * (1 - xx / w)
        - 9 * yy / h
        + 8 * np.cos((xx / w + 0.26 * yy / h) * 3)
        + grain
    )
    metal = Image.fromarray(
        np.clip(value[..., None] + np.array([-2, 2, 4]), 0, 255).astype("uint8")
    )
    sh = Image.new("RGBA", im.size)
    ImageDraw.Draw(sh).rounded_rectangle(
        (x + 5, y + 9, x + w + 6, y + h + 8), 19, fill=(0, 0, 0, 170)
    )
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    d = ImageDraw.Draw(im)
    for j, jx in enumerate((71, 202, 355, 483)):
        for dy, col, off in [
            (0, (43, 45, 46), 4),
            (2, (178, 182, 182), 3),
            (4, (104, 108, 106), 3),
            (7, (204, 206, 201), 1),
            (9, (81, 84, 84), 0),
        ]:
            if j == 1:
                col = (64 - dy * 3, 67 - dy * 3, 68 - dy * 3)
            d.rounded_rectangle((jx + off, 18 + dy, jx + 40 - off, 37), 3, fill=col)
    mask = Image.new("L", (w, h))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), 16, fill=255)
    im.paste(metal, (x, y), mask)
    d.rounded_rectangle(
        (x, y, x + w - 1, y + h - 1), 16, outline=(104, 112, 114), width=2
    )
    d.rounded_rectangle(
        (x + 2, y + 1, x + w - 4, y + h - 4), 15, outline=(199, 205, 205), width=2
    )
    for jx, caption in [(91, "OUT"), (222, "9V DC"), (375, "EXP"), (503, "IN")]:
        text(d, (jx, 51), caption, 15, anchor="mm")
    ghost(im, (57, 79), 114)
    text(
        d,
        (411, 111),
        "Hauntz!",
        62,
        GOLD,
        SCRIPT,
        "mm",
        stroke_width=2,
        stroke_fill=INK,
    )
    text(d, (413, 159), "PHASE COMPUTER", 19, INK, TYPE, "mm")
    spark(d, 531, 72, 9, INK)
    for wd in controls:
        if wd["kind"] != "knob" or wd["cx"] > 550:
            continue
        cx, cy = wd["cx"], wd["cy"]
        for angle in (-140, -70, 0, 70, 140):
            a = math.radians(angle - 90)
            d.line(
                [
                    (cx + math.cos(a) * 36, cy + math.sin(a) * 36),
                    (cx + math.cos(a) * 39, cy + math.sin(a) * 39),
                ],
                fill=(74, 77, 76),
                width=1,
            )
        text(
            d,
            (cx, cy + knob_size // 2 + name_h // 2),
            wd["param"],
            17,
            GOLD,
            "DejaVuSerif-Bold.ttf",
            "mm",
            stroke_width=1,
            stroke_fill=INK,
        )
        slot(d, cx, cy + knob_size // 2 + name_h, pill_w, val_h)
    text(d, (238, 380), "EXP TARGET", 16, anchor="mm")
    text(d, (297, 419), "MODE SELECTORS", 18, anchor="mm")
    for i, (name, dirs, col) in enumerate(zip(MODE_NAMES, MODE_DIRECTIONS, MODE_INKS)):
        row = 451 + i * 22
        for x0, direction in zip([212, 382], dirs):
            d.line(
                [
                    (x0 - 5 * direction, row - 6),
                    (x0 + 4 * direction, row),
                    (x0 - 5 * direction, row + 6),
                ],
                fill=col,
                width=2,
            )
        text(d, (297, row), name, 18, col, MED, "mm")
    gc_mark.stamp(im, 239, 542, 116, INK)


def slot(d, cx, y, w, h):
    d.rounded_rectangle(
        (cx - w // 2, y, cx + w // 2, y + h - 1),
        4,
        fill=(217, 217, 201),
        outline=(131, 133, 123),
    )


CARD_X = 578
LEFT = 608
RIGHT = 1222


def card(im, title, section):
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((CARD_X + 3, 36, 1254, 612), 9, fill=(16, 20, 20))
    d.rounded_rectangle((CARD_X, 32, 1250, 607), 9, fill=PAPER)
    text(d, (LEFT, 59), "GREASYCRATEZ   /   MODULATION", 17, MUTED)
    text(d, (RIGHT, 59), "GC–76", 18, MUTED, anchor="rm")
    d.line((LEFT, 81, RIGHT, 81), fill=INK, width=2)
    text(d, (LEFT - 2, 115), title, 40, INK, TYPE)
    text(d, (RIGHT, 120), section, 18, MUTED, anchor="rm")


def mode_strip():
    w, h = 614, 306
    strip = Image.new("RGB", (w, h * 4))
    for i, name in enumerate(MODE_NAMES):
        fr = Image.new("RGB", (w, h), GRAPH)
        d = ImageDraw.Draw(fr)
        text(d, (24, 26), "SWEEP MODE", 17, (182, 202, 191))
        text(
            d, (w - 22, 27), ("%02d  /  04" % (i + 1)), 17, (182, 202, 191), anchor="rm"
        )
        text(d, (22, 63), name, 38, PAPER, TYPE)
        # Successive contours illustrate the modulation direction. They are printed diagrams.
        x0, x1 = 27, w - 27
        for gx in np.linspace(x0, x1, 9):
            for gy in range(101, 217, 16):
                d.point((int(gx), gy), fill=(135, 152, 139))
                d.point((int(gx) + 1, gy), fill=(135, 152, 139))
        curves = Image.new("RGBA", (w * 3, 142 * 3))
        pen = ImageDraw.Draw(curves)
        for j in range(13):
            pts = []
            for x in range(x0, x1 + 1):
                t = (x - x0) / (x1 - x0)
                s = j / 12
                if i == 0:
                    signal = math.sin(2 * math.pi * (1.12 * t - 0.14 + 0.22 * s))
                elif i == 1:
                    signal = 0.0
                else:
                    env = (1 - math.exp(-9 * t)) * math.exp(-2.25 * t)
                    signal = (1 if i == 2 else -1) * (env * 2.8 - 0.8)
                py = 144 + 3.2 * j - (28 + 12 * s) * signal
                pts.append((x * 3, (py - 89) * 3))
            c = tuple(round(a + (b - a) * s) for a, b in zip((78, 112, 104), GOLD))
            pen.line(pts, fill=c, width=5 if j == 12 else 3)
        curves = curves.resize((w, 142), Image.Resampling.LANCZOS)
        fr.paste(curves, (0, 89), curves)
        d.line((24, 238, w - 24, 238), fill=(105, 123, 112))
        text(
            d,
            (24, 269),
            [
                "Action sets sweep speed.",
                "Action sets the parked position.",
                "Action sets the rising envelope depth.",
                "Action sets the falling envelope depth.",
            ][i],
            24,
            PAPER,
            MED,
        )
        strip.paste(fr, (0, i * h))
    return strip


def status_strip(options):
    w, h = 175, 31
    strip = Image.new("RGB", (w, 2 * h), PAPER)
    for i, s in enumerate(options):
        text(ImageDraw.Draw(strip), (1, h * i + 15), s, 23, INK, SANS)
    return strip


def draw_page(name, controls, knob_size, name_h, pill_w, val_h):
    im = base()
    enclosure(im, controls, knob_size, name_h, pill_w, val_h)
    d = ImageDraw.Draw(im)
    if name == "PEDAL":
        card(im, "Phase computer", "OPERATING CARD")
        for x, title in [(LEFT, "EXPRESSION TARGET"), (821, "SWEEP"), (1034, "OUTPUT")]:
            text(d, (x, 510), title, 17, MUTED)
            d.line((x, 492, x + 184, 492), fill=MUTED)
        d.line((LEFT, 579, RIGHT, 579), fill=INK, width=2)
    elif name == "SECRET":
        card(im, "Secret controls", "MODULATION")
        for x, title in [(LEFT, "SWEEP"), (927, "CONTROL INPUT")]:
            d.line((x, 152, x + 287, 152), fill=INK, width=2)
            text(d, (x, 168), title, 17, MUTED)
    else:
        card(im, "MIDI assignments", "HOST MAPPING")
        for x, w, title in [(LEFT, 283, "CONTROL CHANGE"), (927, 295, "CONTROL INPUT")]:
            d.line((x, 152, x + w, 152), fill=INK, width=2)
            text(d, (x, 169), title, 17, MUTED)
        table = [
            (7, "Volume"),
            (14, "Action"),
            (15, "Mix"),
            (16, "Feedback"),
            (17, "Poles"),
            (18, "Mode"),
            (19, "Exp target"),
            (20, "Pause"),
            (21, "Shape"),
            (22, "Screech"),
            (23, "Attack"),
            (51, "Sync"),
            (100, "Expression"),
            (102, "Engage"),
        ]
        for i, (cc, param) in enumerate(table):
            sy = 201 + 28 * i
            d.line((LEFT, sy + 13, 890, sy + 13), fill=(196, 191, 171))
            text(d, (LEFT + 4, sy), str(cc), 18, MUTED)
            text(d, (LEFT + 64, sy), param, 21)
        text(d, (928, 525), "Assign CCs in your host.", 20, INK, MED)
    if name in ("MIDI", "SECRET"):
        details = {
            "Shape": ("Shape", "LFO waveform"),
            "Screech": ("Screech", "Sweep ceiling"),
            "Attack": ("Attack", "Envelope rise time"),
            "Spread": ("Spread", "Stereo offset"),
            "Expression": ("Expression", "Pedal position"),
            "Sync": ("Clock", "Free  /  MPC"),
            "Exp On": ("Exp jack", "Out  /  Plugged"),
        }
        for wd in controls:
            if wd["param"] not in details:
                continue
            cx = wd["cx"]
            cy = wd.get("cy", wd.get("top", 0) + 35)
            title, sub = details[wd["param"]]
            text(d, (cx + 62, cy - 5), title, 25)
            text(d, (cx + 62, cy + 21), sub, 17, MUTED, MED)
            if wd["kind"] == "knob":
                slot(d, cx, cy + wd["size"] // 2, pill_w, val_h)
    return im
