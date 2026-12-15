// dsp_test.cpp — Hauntz engine: bypass, bend-off, notches, envelope, finiteness.
// Built by tools/run_tests.py. No MPC headers.

#include "haunt_map.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <tuple>
#include <vector>

using namespace hz;

static int gFails = 0;

static void expect(bool ok, const char* msg)
{
    if (!ok) {
        std::printf("FAIL %s\n", msg);
        ++gFails;
    }
}

static Settings base()
{
    float v[kNumParams];
    for (int i = 0; i < kNumParams; ++i) v[i] = kDef[i];
    return toSettings(v, false, 120.f);
}

static void render(Engine& e, const Settings& s, const std::vector<float>& in, std::vector<float>& out, int skip = 0)
{
    e.reset();
    e.set(s);
    out.assign(in.size(), 0.f);
    const int N = 64;
    for (int i = 0; i < (int)in.size(); i += N) {
        const int n = std::min(N, (int)in.size() - i);
        e.process(in.data() + i, in.data() + i, out.data() + i, out.data() + i, n);
    }
    if (skip > 0 && skip < (int)out.size()) out.erase(out.begin(), out.begin() + skip);
}

static float rms(const std::vector<float>& x)
{
    double a = 0;
    for (float v : x) a += (double)v * v;
    return (float)std::sqrt(a / std::max<size_t>(1, x.size()));
}

static float mag(const std::vector<float>& x, float freq, float sr)
{
    double re = 0, im = 0;
    const double w = 2.0 * 3.141592653589793 * freq / sr;
    for (int i = 0; i < (int)x.size(); ++i) {
        re += x[i] * std::cos(w * i);
        im -= x[i] * std::sin(w * i);
    }
    return (float)(std::sqrt(re * re + im * im) * 2.0 / std::max<size_t>(1, x.size()));
}

static std::vector<float> sine(int n, float freq, float sr, float amp)
{
    std::vector<float> x(n);
    for (int i = 0; i < n; ++i) x[i] = amp * std::sin(2.f * 3.14159265f * freq * i / sr);
    return x;
}

int main()
{
    const float sr = 48000.f;
    Engine e;
    e.prepare(sr);

    // Bypass is the input, exactly, even with the knobs somewhere loud.
    {
        Settings s = base();
        s.engage = false;
        s.volume = 1.6f;
        s.feedback = 1.f;
        s.poles = 1.f;
        std::vector<float> in(2048), out;
        for (int i = 0; i < (int)in.size(); ++i) in[i] = 0.25f * std::sin(i * 0.17f) + ((i * 17 % 100) - 50) / 400.f;
        render(e, s, in, out);
        bool same = out.size() == in.size();
        for (size_t i = 0; same && i < in.size(); ++i) same = out[i] == in[i];
        expect(same, "bypass is bit-identical");
    }

    // Bend off ignores the bend knobs.
    {
        std::vector<float> in = sine(4096, 440.f, sr, 0.4f);
        Settings a = base();
        a.bend = false;
        Settings b = a;
        b.drift = b.howl = b.slip = b.invert = b.ghost = b.crush = 1.f;
        b.route = 2;
        std::vector<float> oa, ob;
        render(e, a, in, oa);
        Engine e2;
        e2.prepare(sr);
        render(e2, b, in, ob);
        bool same = oa.size() == ob.size();
        for (size_t i = 0; same && i < oa.size(); ++i) same = oa[i] == ob[i];
        expect(same, "bend off is bit-identical");
    }

    // Silence stays silence (no feedback hiss from nowhere).
    {
        Settings s = base();
        s.feedback = 0.f;
        std::vector<float> in(2048, 0.f), out;
        render(e, s, in, out);
        expect(rms(out) == 0.f, "silence stays silence");
    }

    // Impulse in, then the magnitude of the tail. One render covers the whole band.
    auto response = [&](const Settings& s) {
        std::vector<float> in(4096, 0.f);
        in[256] = 1.f;
        std::vector<float> out;
        render(e, s, in, out);
        float lo = 10.f, hi = 0.f;
        int deep = 0;
        for (int k = 0; k < 64; ++k) {
            const float f = 70.f * std::pow(2.f, k * (7.2f / 63.f));
            const auto tail = std::vector<float>(out.begin() + 200, out.end());
            const float g = mag(tail, f, sr) * (float)tail.size() / 2.f;
            lo = std::min(lo, g);
            hi = std::max(hi, g);
            if (g < 0.35f) ++deep;
        }
        return std::tuple<float, float, int>(lo, hi, deep);
    };

    // A fixed 4-pole phaser notches somewhere in the band, and also passes somewhere.
    {
        Settings s = base();
        s.mode = 1;
        s.action = 0.45f;
        s.mix = 1.f;
        s.feedback = 0.f;
        s.poles = 1.f / 15.f;          // 4 poles
        s.spread = 0.f;
        s.volume = 1.f;
        float lo, hi;
        int deep;
        std::tie(lo, hi, deep) = response(s);
        std::printf("4-pole notch lo %.3f hi %.3f deep %d\n", lo, hi, deep);
        expect(lo < 0.4f && hi > 0.7f, "4-pole manual phaser has a notch and a pass");
    }

    // More poles, more notches.
    auto deepCount = [&](float poles01) {
        Settings s = base();
        s.mode = 1;
        s.action = 0.55f;
        s.mix = 1.f;
        s.feedback = 0.f;
        s.poles = poles01;
        s.spread = 0.f;
        s.volume = 1.f;
        float lo, hi;
        int deep;
        std::tie(lo, hi, deep) = response(s);
        std::printf("poles %.2f lo %.3f deep %d\n", poles01, lo, deep);
        return deep;
    };
    const int d2 = deepCount(0.f);
    const int d32 = deepCount(1.f);
    expect(d32 > d2 + 2, "32 poles notch more often than 2");

    // Envelope up: a loud chord and a quiet chord do not land on the same sweep.
    {
        Settings s = base();
        s.mode = 2;
        s.action = 1.f;
        s.attack = 0.02f;
        s.mix = 1.f;
        s.feedback = 0.f;
        s.poles = 0.35f;
        s.spread = 0.f;
        s.screech = 0.85f;
        const float chord[] = { 220.f, 554.f, 1480.f };
        auto chordIn = [&](float amp) {
            std::vector<float> x(10000, 0.f);
            for (float f : chord)
                for (int i = 0; i < (int)x.size(); ++i)
                    x[i] += amp * std::sin(2.f * 3.14159265f * f * i / sr);
            return x;
        };
        std::vector<float> ol, oq;
        render(e, s, chordIn(0.25f), ol, 5000);
        render(e, s, chordIn(0.008f), oq, 5000);
        float diff = 0.f;
        for (float f : chord) {
            const float gl = mag(ol, f, sr) / 0.25f;
            const float gq = mag(oq, f, sr) / 0.008f;
            diff += std::fabs(gl - gq);
            std::printf("env %g Hz loud %.3f quiet %.3f\n", f, gl, gq);
        }
        expect(diff > 0.15f, "envelope up moves with level");
    }

    // High feedback stays finite and actually changes the tone.
    {
        Settings quiet = base();
        quiet.feedback = 0.f;
        quiet.mode = 1;             // parked, so the resonance sits on this note
        quiet.action = 0.32f;
        quiet.poles = 0.2f;
        Settings hot = quiet;
        hot.feedback = 0.92f;
        std::vector<float> in = sine(12000, 220.f, sr, 0.2f), oq, oh;
        render(e, quiet, in, oq, 2000);
        render(e, hot, in, oh, 2000);
        bool finite = true;
        float peak = 0.f;
        for (float v : oh) {
            if (!std::isfinite(v)) finite = false;
            peak = std::max(peak, std::fabs(v));
        }
        std::printf("feedback peak %.3f rms quiet %.3f hot %.3f\n", peak, rms(oq), rms(oh));
        expect(finite && peak < 1.4f, "high feedback stays finite and under 1.4");
        expect(std::fabs(rms(oh) - rms(oq)) > 0.01f, "feedback changes the level");
    }

    // A block of wild settings does not explode.
    {
        Settings s = base();
        s.bend = true;
        s.drift = 0.8f;
        s.howl = 0.7f;
        s.slip = 0.6f;
        s.invert = 0.5f;
        s.ghost = 0.8f;
        s.crush = 0.4f;
        s.route = 2;
        s.feedback = 1.f;
        s.poles = 1.f;
        s.screech = 1.f;
        s.mode = 0;
        std::vector<float> in(8000), out;
        uint32_t r = 1;
        for (float& v : in) {
            r = r * 1664525u + 1013904223u;
            v = ((int)(r >> 16) % 2000 - 1000) / 1200.f;
        }
        render(e, s, in, out);
        bool finite = true;
        float peak = 0.f;
        for (float v : out) {
            if (!std::isfinite(v)) finite = false;
            peak = std::max(peak, std::fabs(v));
        }
        std::printf("stress peak %.3f\n", peak);
        expect(finite && peak < 1.5f, "stress stays finite");
    }

    if (gFails) {
        std::printf("%d FAIL\n", gFails);
        return 1;
    }
    std::printf("PASS\n");
    return 0;
}
