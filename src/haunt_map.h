// haunt_map.h — plain knob values to engine settings, and the factory programs.
//
// SPDX-License-Identifier: MIT

#pragma once

#include "haunt_engine.h"
#include "haunt_params.h"

#include <cmath>
#include <vector>

namespace hz {

inline float u01(float knob) { return std::clamp(knob, 0.f, 127.f) / 127.f; }

inline int polesOf(float knob)
{
    int step = (int)std::lround(std::clamp(knob, 0.f, 127.f) / 127.f * 15.f);
    if (step < 0) step = 0;
    if (step > 15) step = 15;
    return 2 + 2 * step;
}

inline Settings toSettings(const float* v, bool syncActive, float bpm)
{
    Settings s;
    s.volume = std::max(0.f, v[kVolume]) / 100.f;
    s.action = u01(v[kAction]);
    s.mix = u01(v[kMix]);
    s.feedback = u01(v[kFeedback]);
    s.poles = u01(v[kPoles]);
    s.mode = (int)v[kMode];
    s.xpd = v[kXpd] >= 0.5f ? 1 : 0;
    s.pause = v[kPause] >= 0.5f;
    s.engage = v[kEngage] >= 0.5f;
    s.shape = u01(v[kShape]);
    s.screech = u01(v[kScreech]);
    s.attack = u01(v[kAttack]);
    s.spread = u01(v[kSpread]);
    s.expression = u01(v[kExpression]);
    s.expOn = v[kExpOn] >= 0.5f;
    s.sync = v[kSync] >= 0.5f;
    s.syncActive = syncActive;
    s.bpm = bpm;
    s.drift = u01(v[kDrift]);
    s.howl = u01(v[kHowl]);
    s.slip = u01(v[kSlip]);
    s.invert = u01(v[kInvert]);
    s.ghost = u01(v[kGhost]);
    s.crush = u01(v[kCrush]);
    s.route = (int)v[kRoute];
    s.bend = v[kBend] >= 0.5f;
    return s;
}

// Knob 100 on Volume is unity. Action ~78 is about 1 Hz. Poles 16 is six poles.
constexpr float kDef[kNumParams] = {
    100.f,             // Volume
    78.f, 100.f, 32.f, 16.f,
    0.f,               // Mode: Standard
    0.f,               // Xpd: Action
    0.f, 1.f,          // Pause off, Engage on
    48.f, 76.f, 22.f,  // Shape, Screech, Attack
    26.f,              // Spread
    0.f, 0.f, 0.f,     // Expression, Exp on, Sync
    0.f, 0.f, 0.f, 0.f,
    0.f, 0.f, 0.f, 0.f
};

struct ProgOverride { int index; float value; };

inline std::vector<float> programFrom(std::initializer_list<ProgOverride> overs)
{
    std::vector<float> v(kDef, kDef + kNumParams);
    for (const auto& o : overs) v[(size_t)o.index] = o.value;
    return v;
}

}  // namespace hz
