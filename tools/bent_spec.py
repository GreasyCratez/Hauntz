"""bent_spec.py — Hauntz's BENT page. The phase-computer board after a bender got to it.

Pewter solder mask (the pedal's own silver), a sheet ghost with a fax curl in the copper, REV GC-76.
The mask and the ghost are registered here, so tools/bent_board.py stays the shared one.
Q-Links in two columns, top to bottom.
"""

import math

import bent_board as bb

bb.MASKS.setdefault("pewter", dict(
    sub=(78, 84, 90), pour=(168, 174, 180), hi=(206, 210, 214), hi2=(228, 230, 232),
    hatch=(196, 200, 204), panel=(36, 40, 44), line=(236, 232, 220),
    dim=(210, 206, 196), edge=(48, 52, 56), bevel=(150, 156, 162)))

_mascot_mask = bb.mascot_mask


def _ghost_mask(kind, x, y, s=1.0):
    """A sheet ghost whose hem curls into a fax receipt. Hauntz's mascot, drawn, not traced."""
    if kind != "faxghost":
        return _mascot_mask(kind, x, y, s)
    from PIL import Image, ImageDraw
    m = Image.new("L", (bb.W * bb.K, bb.H * bb.K), 0)
    d = ImageDraw.Draw(m)
    extras, dots = [], []

    def T(px, py):
        return (x + px * s, y + py * s)

    def ell(cx, cy, rx, ry, fill=255):
        ax, ay = T(cx, cy)
        bb._ell(d, ax, ay, rx * s, ry * s, fill)

    def poly(points, fill=255):
        d.polygon(bb.pts([T(*q) for q in points]), fill=fill)

    ell(0, -20, 70, 62)                                          # the head
    poly([(-68, -10), (68, -10), (78, 70), (48, 96), (20, 74), (0, 100),
          (-24, 72), (-52, 98), (-80, 64)])                      # the sheet, wavy hem
    ell(-22, -28, 10, 14, 0)                                     # eyes, cut out
    ell(22, -28, 10, 14, 0)
    # the fax curl, off the right hem
    curl = []
    for i in range(28):
        t = i / 27
        ang = t * math.pi * 1.35
        curl.append(T(70 + math.cos(ang) * (18 + t * 22), 20 + math.sin(ang) * (10 + t * 16) + t * 30))
    extras.append((curl, 3.2))
    for k in range(4):
        yy = 8 + k * 14
        extras.append((bb.pts([T(78, yy), T(108, yy + 6)]), 1.4))
    dots.append((T(96, 78)[0], T(96, 78)[1], 5 * s))
    return m, extras, dots


bb.mascot_mask = _ghost_mask

COL_X = (40, 962)
ROW_Y = (44, 186, 328, 470)


def _slot_box(row, col):
    return COL_X[row], ROW_Y[col], bb.SLOT_W, bb.SLOT_H


def _qlink_rects():
    return ["%d %d %d %d" % (x - 6, ROW_Y[0] - 6, bb.SLOT_W + 12, ROW_Y[3] + bb.SLOT_H - ROW_Y[0] + 12) for x in COL_X]


bb.slot_box = _slot_box
bb.qlink_rects = _qlink_rects
bb.SLOT_X = list(COL_X)


def qlink_columns(spec):
    return [[c["param"] for c in spec["top"]], [c["param"] for c in spec["bottom"]]]


LPAD = bb.SLOT_W + 14
RPAD = -14


def lpad(k):
    return (COL_X[0] + LPAD, ROW_Y[k] + bb.SLOT_H + 14)


def rpad(k):
    return (COL_X[1] + RPAD, ROW_Y[k] - 14)


# The phase computer: four quad allpass packages, the sweep LFO, the envelope, the pole counter.
U1 = (470, 150)
U2 = (680, 150)
U3 = (470, 300)
U4 = (680, 300)
U5 = (560, 430)          # LFO
Y1 = (430, 450)          # its crystal (DRIFT)
ENV = (800, 430)         # envelope follower
MCU = (700, 500)         # pole counter
FB = (560, 210)          # feedback trim (HOWL)


def parts(d, lyr):
    _ = lyr
    for (x, y), name, sub in (
        (U1, "ALLPASS", "A1-A4"), (U2, "ALLPASS", "A5-A8"),
        (U3, "ALLPASS", "A9-A12"), (U4, "ALLPASS", "A13-A16"),
    ):
        bb.dip(d, x, y, 14, 120, 48, [name, sub], print_size=12)
    bb.dip(d, U5[0], U5[1], 8, 96, 40, ["LFO", "SWEEP"], print_size=13)
    bb.crystal(d, Y1[0], Y1[1], "32.768")
    bb.silk_text(d, (Y1[0] - 8, Y1[1] - 28), "Y1", 12)
    bb.body_contact(d, Y1[0] + 28, Y1[1] - 8)
    bb.body_contact(d, Y1[0] + 28, Y1[1] + 16)
    bb.trimpot(d, FB[0], FB[1], 22, 40)
    bb.silk_text(d, (FB[0] - 16, FB[1] + 20), "FB", 12)
    bb.dip(d, ENV[0], ENV[1], 8, 100, 40, ["ENV", "FOLLOW"], print_size=12)
    bb.dip(d, MCU[0], MCU[1], 16, 110, 40, ["POLES", "8-BIT"], print_size=12)
    bb.film_box(d, 390, 200, 36, 16, "100n")
    bb.resistor(d, 360, 250, 430)


def on_tape(d, lyr):
    _ = lyr


PRODUCT = "Hauntz"
DEMO = {"Drift": (0.4, "40 %"), "Howl": (0.2, "20 %"), "Slip": (0.0, "Off"), "Invert": (0.0, "Off"),
        "Ghost": (0.35, "35 %"), "Crush": (0.0, "Off"), "Route": (0, ""), "Bend": (0, "")}

SPEC = dict(
    mask="pewter",
    title="HAUNTZ",
    rev="REV GC-76",
    mascot=("faxghost", 600, 250, 0.72),
    seed=76,
    legend=(500, 548),
    mark_w=96,
    top=[
        dict(kind="knob", param="Drift", name="Drift", pad_dx=LPAD, to=(Y1[0], Y1[1]),
             path=bb.route_hv(lpad(0), (Y1[0] - 10, Y1[1]))),
        dict(kind="knob", param="Howl", name="Howl", pad_dx=LPAD, to=(FB[0], FB[1]),
             path=bb.route_hv(lpad(1), (FB[0] - 8, FB[1]))),
        dict(kind="knob", param="Slip", name="Slip", pad_dx=LPAD, to=(MCU[0] - 40, MCU[1]),
             path=bb.route_hv(lpad(2), (MCU[0] - 50, MCU[1] - 10))),
        dict(kind="knob", param="Invert", name="Invert", pad_dx=LPAD, to=(U3[0], U3[1] + 30),
             path=bb.route_hv(lpad(3), (U3[0] - 20, U3[1] + 24))),
    ],
    bottom=[
        dict(kind="knob", param="Ghost", name="Ghost", pad_dx=RPAD, to=(U4[0] + 40, U4[1]),
             path=bb.route_hv(rpad(0), (U4[0] + 50, U4[1]))),
        dict(kind="knob", param="Crush", name="Crush", pad_dx=RPAD, to=(MCU[0] + 40, MCU[1]),
             path=bb.route_hv(rpad(1), (MCU[0] + 50, MCU[1]))),
        dict(kind="seg", param="Route", name="Route", options=["Stock", "Notch", "Sing"]),
        dict(kind="toggle", param="Bend", name="BEND", sub="down = stock", sub2="up = bent"),
    ],
    traces=[
        [(U1[0] + 60, U1[1]), (U2[0] - 60, U2[1])],
        [(U2[0], U2[1] + 24), (U2[0], U4[1] - 24)],
        [(U4[0] - 60, U4[1]), (U3[0] + 60, U3[1])],
        [(U5[0] + 48, U5[1]), (ENV[0] - 50, ENV[1])],
        [(Y1[0] + 16, Y1[1]), (U5[0] - 48, U5[1])],
    ],
    parts=parts,
    tape=[],
    on_tape=on_tape,
    wires=[
        ((Y1[0] + 28, Y1[1]), (500, 460), (500, 480), (U5[0] - 20, U5[1] + 16), (236, 200, 80)),
        ((FB[0], FB[1] + 12), (FB[0], 250), (U2[0] - 40, 250), (U2[0] - 20, U2[1] + 20), (200, 80, 70)),
        ((MCU[0] - 20, MCU[1] - 16), (640, 470), (640, 340), (U4[0], U4[1] + 24), (80, 140, 200)),
        ((ENV[0], ENV[1] - 18), (800, 360), (760, 360), (U5[0] + 20, U5[1] - 16), (220, 180, 60)),
    ],
    leads=[],
    glue=[(FB[0], FB[1], 26, 18)],
    kapton=[(Y1[0] + 10, Y1[1], 36, 14, -8, 11)],
    sticker=(1188, 250),
    notes=[
        (390, 78, "finger the clock", 18, -4),
        (760, 78, "let it sing", 18, 3),
        (340, 360, "drop a stage", 17, -3),
        (832, 296, "follow the pick", 17, 4),
    ],
    stars=[(360, 200)],
    tag=(860, 560),
)
