# Hauntz CC map

The MIDI page lists suggested CC assignments for host MIDI learn. Assign the controller to the named plugin
parameter in the host. The table leaves the BENT parameters, Spread and Exp On unassigned.

| Parameter | Index | CC | Notes |
|---|---|---|---|
| Volume | 0 | 7 | Knob 100 is unity. The host nudges this on load. |
| Action | 1 | 14 | Speed, or a parked position, or envelope depth. Depends on Mode. |
| Mix | 2 | 15 | 0 dry, 127 fully wet. |
| Feedback | 3 | 16 | Resonance. Sings near the top; Howl on BENT pushes it further. |
| Poles | 4 | 17 | 2, 4, 6 … 32. |
| Mode | 5 | 18 | 0 Standard, 1 Manual, 2 Env Up, 3 Env Down. Both toggles are this one control. |
| Xpd | 6 | 19 | 0 expression drives Action, 1 it drives Poles. |
| Pause | 7 | 20 | Holds the sweep where it is. |
| Engage | 8 | 102 | Off is true bypass. |
| Shape | 9 | 21 | Saw, triangle, sine, square. Secret menu. |
| Screech | 10 | 22 | Top of the sweep. Secret menu. |
| Attack | 11 | 23 | Envelope attack. Secret menu. |
| Spread | 12 | — | Right side behind the left. Ours. |
| Expression | 13 | 100 | The virtual expression pedal, 0–127. |
| Exp On | 14 | — | Plug the expression jack in. |
| Sync | 15 | 51 | Follow the MPC tempo while the transport is playing. |
| Drift, Howl, Slip, Invert, Ghost, Crush, Route, Bend | 16–23 | — | BENT. Ignored while Bend is off. |
