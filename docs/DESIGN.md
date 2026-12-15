# Hauntz

A 32-pole phase computer for the MPC. Modelled on the white phase-computer pedal. The name Hauntz is a proposal
and can still change: nothing is released, so the uid `Hntz` can change with it until someone installs a build.

## Reskin 2026-12-14

The front photograph and detail crops are in `briefs/Hauntz-ref/`. The Hauntz mark pairs a black paper-trail
ghost with gold lettering. The operating card uses the same warm ink and a dark green field for its diagrams.

| Part | Ghost Fax | Hauntz 0.1.1 |
|---|---|---|
| Enclosure | Silver die-cast case, portrait, four top jacks | Grain and bevel on a portrait silver face. The face is wider to fit touch targets, values and Q-Link frames. |
| Knobs | Dark lobed caps, white radial pointers | Five fluted phenolic knobs with ivory pointers and machined collars. Legends sit below the dials. |
| Lettering and art | Outlined gold display lettering, stars | A continuous Hauntz! wordmark beside Volume, outlined gold knob labels and an original ghost with a curling paper trail. |
| Mode and expression | Three chrome bats, Xpd in the middle | The outer bats share one four-state control. Standard >>, Manual ><, Envelope up <<, Envelope down <>. |
| Footswitches and LEDs | Two metal domes with a lamp on either side | Reflective washers, raised caps and two parameter-linked lamps. The operating card also spells out each state. |
| Maker mark | Lettered signature between the stomps | Greasy.wtf stamped between Pause and Bypass. |
| Additional controls | Secret controls reached through the footswitches | SECRET has dedicated controls. MIDI shows the CC chart. Both keep the pedal playable on the left. |

## Sound

Thirty-two one-pole allpasses, one coefficient, tapped every two stages so Poles crossfades from 2 to 32. The notch
is half the dry plus half the allpass. Feedback comes back from the allpass and is soft-kneed, so a high setting
sings instead of hashing. Screech sets the top of the sweep (about 72 Hz up to a few kHz, and higher when it is
open). Standard runs an LFO. Manual parks the sweep. Envelope up and down follow the input, with Attack from the
secret menu. Pause holds the coefficient. Spread puts the right side behind the left. Sync uses the MPC tempo
while the transport is playing and the free rate otherwise.

Engage off copies the input exactly. Bend off does not run the extra paths, so it matches the stock path bit for bit.

Bends (REV GC-76): Drift wobbles the LFO clock, Howl adds feedback, Slip jitters the pole count, Invert flips the
notch, Ghost mixes a lower 8-stage cascade, Crush bit-reduces the wet, Route picks Stock / Notch / Sing.

## Sources

Control list and the secret menu: Get Offset, Guitar.com, Guitar Pedal X, a Japanese blog, Music Store, Perfect
Circuit, Effects Database, read 2026-12-13. The mode-chart directions are from the photo, not from a written chart
(the written charts disagreed with each other). No official MIDI implementation. CC numbers in `docs/CC-MAP.md` are ours.

Tone3000, searched 2026-12-13 in the browser: "ghost fax" returned Ghost Note Audio amplifier captures, not this
pedal. "dwarfcraft" returned no tones. A moving phaser cannot be captured as a NAM amp profile. Nothing from
Tone3000 is in the plugin.

Not verified on the hardware. The ranges (rate about 0.035–9 Hz, screech ceiling, feedback amount) are our reading
of the descriptions, not a measurement of a unit.

## Knob FX

shortName HAUNTZ. Action, Poles, Mix. SHIFT: Feedback, Mode, Shape. Program 0 (Init) is engaged, so the Sample's
six knobs are a working phaser with no other page.

## 3D pedal 0.2.0 (2026-12-14)

Same route as Howlz 0.2.0 and Junkz 0.2.0 (handbook `references/pedal-3d-process.md`). `tools/face_geom.py` holds the
positions (measured off `briefs/Hauntz-ref/photo_front.jpg`), `tools/face_paint.py` paints the flat print (face.png and the
ink mask), `tools/render_pedal.py` (Blender 5.1) bakes `tools/chassis/pedal.png`, `anchors.json` and the toggle patches,
`tools/make_skin.py` draws the live parts and the deck. Choices:

- Silver powder-coat box, rolled edge; ink is plain enamel, bare coat is metal. Camera 15 degrees from straight down, so the
  Volume legend sits left of its knob (the gap under it is hidden by the row knobs).
- Mode toggles lean sideways (">" right, "<" left) so they read like the printed chart; one film strip over the four Mode
  values on each, Xpd is a two-position patch.
- Lamps: the plate carries the dark lenses; the lit frames are drawn on top (led_glow.py adds the halo). Both footswitches are
  clear buttons over the rendered stomps (Pause and Engage).
- The deck holds the Q-Link columns of 0.1.1, unchanged, so saved projects and mappings keep working. The old operating card
  and its mode diagrams are gone; the MODE cell shows the two toggles and the mode's name.
- No top jacks are modelled: the camera cannot see the back wall. Their captions stay in the print.
