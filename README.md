# Hauntz

![Hauntz](docs/screenshots/hauntz.png)

A 32-pole phase computer for Akai MPC standalones: standard, manual and envelope sweeps, a Poles knob from 2 to 32,
feedback that sings instead of hashing, and a secret page for the sweep shape, the top of the sweep and the envelope
attack. A GreasyCratez recreation: our own code and our own face, no brand, logo or text of the original in the plugin.

- uid `Hntz`, version 0.2.2, effect (stereo in / stereo out).
- Needs MPC OS 3.10.1 or later, with External Plugin Support on (Preferences > Enhancements (Beta) > Enable
  Enhancements and External Plugin Support). On the MPC Sample it runs as Knob FX (firmware 1.4.0 or later; MIDI
  Config > Dev Enhancements (Beta), then Custom Plug-In Support). It does not load as an instrument. No MIDI in or out.

## Controls

- **Volume** parameter 0 (the host nudges it on load; gain only). **Action** sweep rate, or the parked position, or envelope depth, depending on Mode.
- **Mix**, **Feedback**, **Poles** (2 to 32 in steps of two).
- **Mode** Standard (LFO), Manual (parked), Env Up, Env Down (follow the input). **Xpd** points the expression at Action or Poles.
- **Pause** holds the sweep. **Engage** off is bit-exact bypass.
- SECRET page: **Shape** (saw, triangle, sine, square), **Screech** (top of the sweep), **Attack** (envelope attack).
- Ours: **Spread** (right side behind the left), **Expression**, **Exp On**, **Sync** (follow the MPC tempo while playing).

## Pages and Q-Links

PEDAL, SECRET, MIDI (a chart of suggested CC numbers for host MIDI learn, see docs/CC-MAP.md) and BENT. Q-Links are vertical columns.

## BENT

Inert while Bend is down (stock path, bit for bit): Drift, Howl, Slip, Invert, Ghost, Crush and Route (Stock / Notch / Sing).

## Programs (16)

Init, Slow Hand, Four Pole, Jet, Thirty Two, Manual, Pick Up, Fall Down, Ringing, Laser, Sawtooth, Wide, and four Bent programs.

## MPC Sample (Knob FX)

shortName `HAUNTZ`. Knobs: Action, Poles, Mix. With Shift: Feedback, Mode, Shape. Program 0 is engaged.

## Install

Copy `GreasyCratez - VST - Hauntz` (from the release zip) into a `VST2 Plugins` folder on a drive the MPC can see.

## Changes

- 0.2.2: skin only. The pedal and its control deck now lie on a butcher-block desk. Tested on the MPC Key 61.
- 0.2.1: BENT Slip fixed: sample-and-hold random pole offset (2-8 Hz, glided) so the pole count audibly wanders (was averaged away). Tested on an MPC Key 61 (2026-12-17).
- 0.2.0: new 3D pedal skin. Sound, parameters and Q-Link map unchanged.
- 0.1.x: first builds.

## Status

Tested on an MPC Key 61 (MPC OS 3.10.1.12) before release. Offline: DSP tests, validator 0 errors, host_sim PASS.
The ranges (rate, sweep top, feedback amount) are our reading of public descriptions, not a measurement of a unit.
Not run on an MPC Sample.

## Contact

Found a bug? Open an issue here with the plugin version, your MPC model and MPC OS version.
Anything else: [support@greasy.wtf](mailto:support@greasy.wtf). New releases and announcements:
[Discord](https://greasy.wtf/discord). Made something with it? We love being tagged:
[X @GreasyCratez](https://x.com/GreasyCratez) · [Instagram @greasy.wtf](https://instagram.com/greasy.wtf),
or post it in #show-and-tell on [Discord](https://greasy.wtf/discord).
All GreasyCratez plugins: [greasy.wtf/cratez](https://greasy.wtf/cratez) and [mpcplug.com](https://mpcplug.com).
The plugins are free. [Leave a tip](https://ko-fi.com/greazy).

## Licence

MIT, see LICENSE.
