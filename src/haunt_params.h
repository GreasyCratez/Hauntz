// haunt_params.h — Hauntz parameter order. Frozen once anyone has a project: only ever append.
//
// SPDX-License-Identifier: MIT
//
// Modelled on a 32-pole "phase computer" pedal (four modes, a poles knob, a secret menu on the two
// footswitches, expression on Action or Poles). That pedal has no MIDI, so the CC numbers are ours,
// written in the family's order. See docs/CC-MAP.md and docs/DESIGN.md.

#pragma once

namespace hz {

enum P
{
    kVolume,                              // 0  the pedal's volume. The host nudges param 0; a level is harmless.
    kAction, kMix, kFeedback, kPoles,     // the row, then the centred volume sits above Mix on the face
    kMode,                                // 0 Standard, 1 Manual, 2 Env Up, 3 Env Down (the two toggles, one control)
    kXpd,                                 // expression destination: 0 Action, 1 Poles
    kPause, kEngage,                      // footswitches. Engage off = true bypass (bit-identical dry).
    kShape, kScreech, kAttack,            // the secret menu (both footswitches on the pedal)
    kSpread,                              // ours: the right side runs behind the left
    kExpression, kExpOn, kSync,           // virtual expression jack, and follow the MPC tempo
    kDrift, kHowl, kSlip, kInvert,        // BENT, inert while Bend is off
    kGhost, kCrush, kRoute, kBend,
    kNumParams
};

// CC per parameter. -1 = no CC (ours, or a bend). Our chart, not the pedal's (it has none).
constexpr int kCC[kNumParams] = {
    7,
    14, 15, 16, 17,
    18,
    19,
    20, 102,
    21, 22, 23,
    -1,
    100, -1, 51,
    -1, -1, -1, -1,
    -1, -1, -1, -1,
};

}  // namespace hz
