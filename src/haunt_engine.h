// haunt_engine.h — Hauntz: a 32-pole phase computer.
//
// SPDX-License-Identifier: MIT
//
// Signal flow, per channel (the right side can run up to half a sweep behind the left):
//
//   dry  +  feedback  ->  soft knee (only once feedback is doing something)
//        ->  32 one-pole allpasses, one coefficient, swept together
//        ->  tap after 2, 4, ... 32 poles and crossfade, so the Poles knob never clicks
//        ->  notches = half dry + half allpass  (the invert bend slides this toward half dry − half allpass)
//        ->  mix back with dry, then Volume
//
// The allpass is y = a x + z, z' = x − a y. a = (tan(pi*fc/sr) − 1) / (tan(pi*fc/sr) + 1),
// so each stage sits at −90 degrees at fc. fc runs from a low floor up to the screech ceiling.
// tan/exp2 run every 8 samples; the position itself slews every sample.
// Feedback is taken from the allpass (Stock), from the notch (Notch) or from a brightened allpass (Sing),
// then soft-kneed so a singing pole stays a tone. Engage off copies the input exactly and skips the rest.
// Bend off is bit-identical to the stock path: every bend is gated and the extra allpasses are not run.
//
// No allocation. Coefficient, rate and envelope constants are refreshed per block; the sweep moves per sample.

#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

namespace hz {

struct Settings
{
    float volume = 1.f;       // linear, 1 = unity (knob 100)
    float action = 0.55f;     // 0..1
    float mix = 0.75f;
    float feedback = 0.25f;
    float poles = 0.13f;      // 0..1 -> 2..32 poles
    int mode = 0;             // 0 standard, 1 manual, 2 env up, 3 env down
    int xpd = 0;              // 0 action, 1 poles
    bool pause = false;
    bool engage = true;
    float shape = 0.45f;      // 0 saw, ~0.4 triangle, ~0.7 sine, 1 square
    float screech = 0.6f;     // top of the sweep
    float attack = 0.2f;      // envelope attack, 0..1
    float spread = 0.2f;      // 0..1, right side behind
    float expression = 0.f;
    bool expOn = false;
    bool sync = false;
    bool syncActive = false;  // host is playing and told us a tempo
    float bpm = 120.f;
    float drift = 0.f, howl = 0.f, slip = 0.f, invert = 0.f, ghost = 0.f, crush = 0.f;
    int route = 0;            // 0 stock, 1 notch, 2 sing. Ignored unless bend.
    bool bend = false;
};

class Engine
{
public:
    void prepare(float sampleRate)
    {
        sr_ = sampleRate > 1000.f ? sampleRate : 48000.f;
        reset();
    }

    void reset()
    {
        for (auto& c : ch_) c.clear();
        env_ = 0.f;
        held_ = false;
        heldG_ = 0.2f;
        driftPh_ = 0.f;
        slipSm_ = 0.f;
        slipTgt_ = 0.f;
        slipCnt_ = 0;
        rng_ = 0xA341316Cu;
        primed_ = false;
    }

    void set(const Settings& s) { s_ = s; }

    void process(const float* inL, const float* inR, float* outL, float* outR, int n)
    {
        if (sr_ < 1000.f) prepare(48000.f);
        const float* inRuse = inR ? inR : inL;

        float act = clamp01(s_.action);
        float pol = clamp01(s_.poles);
        if (s_.expOn) {
            if (s_.xpd == 0) act = clamp01(s_.expression);
            else pol = clamp01(s_.expression);
        }

        const bool bend = s_.bend;
        const float howl = bend ? clamp01(s_.howl) : 0.f;
        const float drift = bend ? clamp01(s_.drift) : 0.f;
        const float slip = bend ? clamp01(s_.slip) : 0.f;
        const float invert = bend ? clamp01(s_.invert) : 0.f;
        const float ghost = bend ? clamp01(s_.ghost) : 0.f;
        const float crush = bend ? clamp01(s_.crush) : 0.f;
        const int route = bend ? std::clamp(s_.route, 0, 2) : 0;

        // Full feedback sings; Howl is what pushes it into a tone. Kept under unity so it holds.
        const float fbAmt = std::min(0.93f, clamp01(s_.feedback) * 0.78f + howl * 0.2f);
        const float fLo = 72.f;
        const float oct = 2.0f + clamp01(s_.screech) * 5.5f;   // ceiling ~ 72 Hz * 2^(2..7.5)
        const float spread = clamp01(s_.spread);
        const float mixT = clamp01(s_.mix);
        // The notches sit under unity. This brings Volume 100 (shown as 0 dB) up to about bypass.
        const float gainT = std::max(0.f, s_.volume) * 1.26f;
        const float poleT = std::min(15.f, pol * 15.f);

        float hz = rateHz(act);
        if (s_.sync && s_.syncActive)
            hz = syncHz(act, s_.bpm);

        const float cAtk = coef(0.0015f + clamp01(s_.attack) * clamp01(s_.attack) * 0.45f);
        const float cRel = coef(0.09f + clamp01(s_.attack) * 0.22f);
        const float cG = coef(0.004f);          // sweep slews, so a mode change does not click
        const float cMix = coef(0.012f);
        const float cFb = coef(0.015f);

        const int mode = std::clamp(s_.mode, 0, 3);
        const bool pause = s_.pause;
        const bool engage = s_.engage;
        const float shape = clamp01(s_.shape);

        if (!primed_) {
            float t0 = 0.5f;
            if (mode == 1) t0 = act;
            else if (mode == 2) t0 = 0.f;
            else if (mode == 3) t0 = 1.f;
            else t0 = wave(0.f, shape);
            for (int c = 0; c < 2; ++c) {
                const float spreadT = (c == 1 && mode == 1) ? std::min(1.f, t0 + spread * 0.12f) : t0;
                ch_[c].g = spreadT;
                ch_[c].a = breakA(spreadT, fLo, oct, sr_);
                ch_[c].ag = breakA(spreadT * 0.55f, fLo, oct, sr_);
                ch_[c].mix = mixT;
                ch_[c].fbAmt = fbAmt;
                ch_[c].pole = poleT;
                ch_[c].gain = gainT;
            }
            primed_ = true;
        }

        for (int i = 0; i < n; ++i) {
            const float dryL = inL[i];
            const float dryR = inRuse[i];

            const float eIn = std::fabs(dryL) + std::fabs(dryR);
            const float cE = eIn > env_ ? cAtk : cRel;
            env_ += cE * (eIn - env_);
            const float envN = env_ / (env_ + 0.18f);   // quiet MPC tracks and hot ones both move it

            if (drift > 0.f) {
                driftPh_ += 0.17f / sr_;
                if (driftPh_ >= 1.f) driftPh_ -= 1.f;
            }
            const float wob = drift > 0.f ? (1.f - std::fabs(2.f * driftPh_ - 1.f)) * 2.f - 1.f : 0.f;
            const float hzNow = hz * (1.f + drift * 0.35f * wob);

            if (slip > 0.f) {
                // Sample-and-hold: a new random pole offset every 1/(2..8 Hz), glided to in ~30 ms,
                // so the pole position audibly wanders (+-5.5 poles-steps at full Slip).
                if (--slipCnt_ <= 0) {
                    rng_ = rng_ * 1664525u + 1013904223u;
                    const float nse = ((rng_ >> 8) & 1023) / 1023.f;   // 0..1
                    slipTgt_ = (nse * 2.f - 1.f) * slip * 5.5f;
                    slipCnt_ = std::max(1, (int)(sr_ / (2.f + 6.f * slip)));
                }
                slipSm_ += 0.0007f * (slipTgt_ - slipSm_);
            } else {
                slipSm_ += 0.01f * (0.f - slipSm_);
            }

            if (pause) {
                if (!held_) { heldG_ = ch_[0].g; held_ = true; }
            } else {
                held_ = false;
                ch_[0].phase += hzNow / sr_;
                if (ch_[0].phase >= 1.f) ch_[0].phase -= 1.f;
            }
            ch_[1].phase = ch_[0].phase + spread * 0.45f;
            if (ch_[1].phase >= 1.f) ch_[1].phase -= 1.f;

            float tL, tR;
            if (pause) {
                tL = tR = 0.f;   // g targets are replaced by the held value below
            } else if (mode == 1) {
                tL = act;
                tR = std::min(1.f, act + spread * 0.12f);
            } else if (mode == 2) {
                tL = envN * act;
                tR = std::min(1.f, tL + spread * 0.08f);
            } else if (mode == 3) {
                tL = 1.f - envN * act;
                tR = std::max(0.f, tL - spread * 0.08f);
            } else {
                tL = wave(ch_[0].phase, shape);
                tR = wave(ch_[1].phase, shape);
            }

            const float gTargetL = pause ? heldG_ : tL;
            const float gTargetR = pause ? heldG_ : tR;
            const float targets[2] = { gTargetL, gTargetR };
            const float drys[2] = { dryL, dryR };
            float wets[2];

            for (int c = 0; c < 2; ++c) {
                Chan& ch = ch_[c];
                ch.g += cG * (targets[c] - ch.g);
                ch.mix += cMix * (mixT - ch.mix);
                ch.fbAmt += cFb * (fbAmt - ch.fbAmt);
                ch.pole += cMix * ((poleT + slipSm_) - ch.pole);
                ch.gain += cMix * (gainT - ch.gain);
                if (ch.pole < 0.f) ch.pole = 0.f;
                if (ch.pole > 15.f) ch.pole = 15.f;
                if ((i & 7) == 0) {
                    ch.a = breakA(ch.g, fLo, oct, sr_);
                    if (ghost > 0.001f) ch.ag = breakA(ch.g * 0.55f, fLo, oct, sr_);
                }
                wets[c] = voice(ch, drys[c], ch.a, ch.ag, ch.fbAmt, route, invert, ghost, crush);
            }

            if (!engage) {
                outL[i] = dryL;
                outR[i] = dryR;
                continue;
            }
            const float mL = ch_[0].mix, mR = ch_[1].mix;
            outL[i] = safe((drys[0] + (wets[0] - drys[0]) * mL) * ch_[0].gain);
            outR[i] = safe((drys[1] + (wets[1] - drys[1]) * mR) * ch_[1].gain);
        }
    }

private:
    struct AP
    {
        float z = 0.f;
        float step(float x, float a)
        {
            const float y = a * x + z;
            z = x - a * y;
            if (std::fabs(z) < 1.0e-20f) z = 0.f;
            return y;
        }
    };

    struct Chan
    {
        AP ap[32];
        AP gap[8];
        float fb = 0.f;
        float lp = 0.f;
        float phase = 0.f;
        float g = 0.2f, mix = 1.f, fbAmt = 0.f, pole = 1.f, gain = 1.f;
        float a = -0.9f, ag = -0.95f;
        void clear()
        {
            for (auto& stage : ap) stage.z = 0.f;
            for (auto& stage : gap) stage.z = 0.f;
            fb = lp = phase = 0.f;
        }
    };

    static float clamp01(float x) { return std::clamp(x, 0.f, 1.f); }

    static float soft(float x)
    {
        // Smooth knee past ±0.55 so a singing feedback loop becomes a tone, not a hash.
        const float ax = std::fabs(x);
        if (ax <= 0.55f) return x;
        const float s = 0.55f + 0.4f * (ax - 0.55f) / (1.f + (ax - 0.55f));
        return std::copysign(s, x);
    }

    static float safe(float x)
    {
        const float ax = std::fabs(x);
        if (ax <= 0.98f) return x;
        const float s = 0.98f + 0.12f * (ax - 0.98f) / (1.f + (ax - 0.98f));
        return std::copysign(s, x);
    }

    float coef(float seconds) const
    {
        const float t = seconds < 0.0001f ? 0.0001f : seconds;
        return 1.f - std::exp(-1.f / (t * sr_));
    }

    static float rateHz(float action)
    {
        // 0.035 Hz (about 28 s) up to about 9 Hz. exp2 once per block-worth, per sample is one multiply later.
        return 0.035f * std::exp2(action * 8.0f);
    }

    static float syncHz(float action, float bpm)
    {
        // One sweep per: 2 bars, 1 bar, 1/2, 1/4, dotted 1/8, 1/8, 1/8 triplet, 1/16.
        static const float beats[8] = { 8.f, 4.f, 2.f, 1.f, 0.75f, 0.5f, 0.333333f, 0.25f };
        const int idx = std::clamp((int)(action * 7.99f), 0, 7);
        const float b = bpm < 20.f ? 120.f : (bpm > 400.f ? 400.f : bpm);
        return (b / 60.f) / beats[idx];
    }

    static float wave(float ph, float shape)
    {
        // shape 0 rising saw, 0.33 triangle, 0.66 sine-ish, 1 square. All in 0..1. No libm.
        const float p = ph - std::floor(ph);
        const float saw = p;
        const float tri = 1.f - std::fabs(2.f * p - 1.f);
        const float x = tri * 2.f - 1.f;
        const float sine = 0.5f + 0.5f * (x * (1.5f - 0.5f * x * x));
        const float sq = p < 0.5f ? 1.f : 0.f;
        if (shape < 0.34f) {
            const float u = shape / 0.34f;
            return saw * (1.f - u) + tri * u;
        }
        if (shape < 0.67f) {
            const float u = (shape - 0.34f) / 0.33f;
            return tri * (1.f - u) + sine * u;
        }
        const float u = (shape - 0.67f) / 0.33f;
        return sine * (1.f - u) + sq * u;
    }

    // Break frequency from a 0..1 sweep position. a is negative for any musical fc.
    static float breakA(float pos, float fLo, float oct, float sr)
    {
        const float p = pos < 0.f ? 0.f : (pos > 1.f ? 1.f : pos);
        float fc = fLo * std::exp2(p * oct);
        const float cap = sr * 0.42f;
        if (fc > cap) fc = cap;
        if (fc < 20.f) fc = 20.f;
        const float t = std::tan(3.14159265f * fc / sr);
        return (t - 1.f) / (t + 1.f);
    }

    static float voice(Chan& ch, float dry, float a, float ag, float fbAmt, int route, float invert, float ghost, float crush)
    {
        float x = dry + ch.fb;
        if (fbAmt > 0.04f) x = soft(x);

        float y = x;
        float taps[16];
        for (int i = 0; i < 32; ++i) {
            y = ch.ap[i].step(y, a);
            if (i & 1) taps[i >> 1] = y;
        }
        const float p = ch.pole;
        const int i0 = (int)p;
        const int i1 = i0 < 15 ? i0 + 1 : 15;
        const float phased = taps[i0] + (taps[i1] - taps[i0]) * (p - (float)i0);

        float fbSrc = phased;
        if (route == 1)
            fbSrc = 0.5f * (dry + phased);
        else if (route == 2) {
            ch.lp += 0.18f * (phased - ch.lp);
            fbSrc = phased + (phased - ch.lp);
        }
        ch.fb = soft(fbSrc) * fbAmt;

        const float nSum = 0.5f * (dry + phased);
        const float nDiff = 0.5f * (dry - phased);
        float wet = nSum + invert * (nDiff - nSum);

        if (ghost > 0.001f) {
            float gy = x;
            for (int i = 0; i < 8; ++i) gy = ch.gap[i].step(gy, ag);
            const float gn = 0.5f * (dry + gy);
            wet = wet * (1.f - 0.55f * ghost) + gn * (0.55f * ghost);
        }

        if (crush > 0.001f) {
            const float steps = 3.f + (1.f - crush) * 120.f;
            wet = std::floor(wet * steps + 0.5f) / steps;
        }
        return wet;
    }

    Chan ch_[2];
    Settings s_;
    float sr_ = 48000.f;
    float env_ = 0.f;
    float heldG_ = 0.2f;
    float driftPh_ = 0.f;
    float slipSm_ = 0.f;
    float slipTgt_ = 0.f;
    int slipCnt_ = 0;
    uint32_t rng_ = 1;
    bool held_ = false;
    bool primed_ = false;
};

}  // namespace hz
