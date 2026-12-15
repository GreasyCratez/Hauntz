"""Hauntz face geometry, shared by the painter (face_paint.py) and the 3D bake (render_pedal.py). No dependencies.

Face units: 340 wide x 428 tall, origin top left, laid out from the reference photo (briefs/Hauntz-ref, never shipped):
the silver phase-computer pedal seen straight down. Model space (Blender): inches, x to the right, y to the back (top of
the pedal), z up, origin under the box's centre.
"""
FW, FH = 340, 428
PED_W = 3.70                         # inches across
PED_L = PED_W * FH / FW              # 4.66 long
PED_H = 1.30                         # box height
UNIT = PED_W / FW                    # inches per face unit

KNOB_R = 25                          # every knob's cap radius, face units
KNOBS = {"Volume": (170, 76), "Action": (52, 143), "Mix": (131, 143), "Feedback": (209, 143), "Poles": (288, 143)}
TOGGLES = {"ModeL": (98, 226), "Xpd": (170, 226), "ModeR": (242, 226)}
LEDS = {"Pause": (51, 226), "Engage": (289, 226)}
LED_R = 6.0
FS = {"Pause": (62, 367), "Engage": (278, 367)}
FS_SCALE = 0.80


def model_xy(u, v):
    """Face units -> model x, y."""
    return (u - FW / 2.0) * UNIT, (FH / 2.0 - v) * UNIT
