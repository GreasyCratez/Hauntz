// Hauntz.cpp — a 32-pole phase computer for the standalone MPC.
//
// SPDX-License-Identifier: MIT
//
// Modelled on the white "phase computer" pedal: Volume, Action, Mix, Feedback, Poles, two mode
// toggles (Standard / Manual / Envelope Up / Envelope Down), an expression destination, Pause and
// Bypass. The secret menu (both footswitches on the hardware) is Shape, Screech and Attack, on the
// SECRET page. The DSP is in haunt_engine.h. This file only maps parameters, formats values and
// ships the programs.
//
// process() never calls the host except the short preset-pick report (gc_preset_report.h). prepare()
// and reset() only raise a flag; the engine resets on the audio thread at the start of the next block.

#include "mpc_plugin.h"
#include "gc_preset_report.h"
#include "haunt_engine.h"
#include "haunt_map.h"
#include "haunt_params.h"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

using namespace hz;

class Hauntz : public mpc::Plugin
{
public:
    Hauntz() : mpc::Plugin(makeInfo())
    {
        using namespace mpc;
        auto knob = [&](const char* id, const char* name, int idx) {
            addParam(floatParam(id, name, 0.0f, 127.0f, kDef[idx], "", 0));
        };
        auto sw = [&](const char* id, const char* name, int idx) {
            addParam(boolParam(id, name, kDef[idx] >= 0.5f));
        };
        auto pick = [&](const char* id, const char* name, std::vector<std::string> c, int idx) {
            addParam(choiceParam(id, name, std::move(c), (int)kDef[idx]));
        };

        knob("volume", "Volume", kVolume);
        knob("action", "Action", kAction);
        knob("mix", "Mix", kMix);
        knob("feedback", "Feedback", kFeedback);
        knob("poles", "Poles", kPoles);
        pick("mode", "Mode", { "Standard", "Manual", "Env Up", "Env Down" }, kMode);
        sw("xpd", "Xpd", kXpd);
        sw("pause", "Pause", kPause);
        sw("engage", "Engage", kEngage);
        knob("shape", "Shape", kShape);
        knob("screech", "Screech", kScreech);
        knob("attack", "Attack", kAttack);
        knob("spread", "Spread", kSpread);
        knob("expression", "Expression", kExpression);
        sw("exp_on", "Exp On", kExpOn);
        sw("sync", "Sync", kSync);
        knob("b_drift", "Drift", kDrift);
        knob("b_howl", "Howl", kHowl);
        knob("b_slip", "Slip", kSlip);
        knob("b_invert", "Invert", kInvert);
        knob("b_ghost", "Ghost", kGhost);
        knob("b_crush", "Crush", kCrush);
        pick("b_route", "Route", { "Stock", "Notch", "Sing" }, kRoute);
        sw("b_bend", "Bend", kBend);
        if (numParams() != kNumParams) mpc::log("Hauntz: parameter count mismatch");
        addPrograms();
    }

    void prepare(double sampleRate, int /*maxBlockSize*/) override
    {
        pendingFs_.store(sampleRate > 1000.0 ? sampleRate : 48000.0, std::memory_order_release);
        resetPending_.store(true, std::memory_order_release);
    }

    void reset() override { resetPending_.store(true, std::memory_order_release); }

    void process(mpc::ProcessContext& ctx) override
    {
        const double newFs = pendingFs_.exchange(0.0, std::memory_order_acq_rel);
        if (newFs > 0.0) { fs_ = newFs; engine_.prepare((float)fs_); resetPending_.store(true); }
        if (resetPending_.exchange(false, std::memory_order_acq_rel)) engine_.reset();

        const int n = ctx.numFrames;
        float v[kNumParams];
        for (int i = 0; i < kNumParams; ++i) v[i] = param(i).toPlain(getNormalised(i));
        const bool syncOn = ctx.transport.playing && ctx.transport.tempoValid;
        engine_.set(toSettings(v, syncOn, (float)std::clamp(ctx.transport.bpm, 20.0, 400.0)));

        const float* inL = ctx.inputs[0];
        const float* inR = ctx.numInputs > 1 ? ctx.inputs[1] : ctx.inputs[0];
        float* outL = ctx.outputs[0];
        float* outR = ctx.numOutputs > 1 ? ctx.outputs[1] : ctx.outputs[0];
        engine_.process(inL, inR, outL, outR, n);
    }

    bool formatValue(int index, float plain, std::string& out) override
    {
        char b[32];
        switch (index) {
        case kVolume: {
            if (plain < 0.5f) { out = "-inf"; return true; }
            const float db = 20.f * std::log10(plain / 100.f);
            std::snprintf(b, sizeof b, "%+.1f dB", db);
            out = b;
            return true;
        }
        case kAction: {
            const int mode = (int)param(kMode).toPlain(getNormalised(kMode));
            const bool sync = param(kSync).toPlain(getNormalised(kSync)) >= 0.5f;
            if (mode == 1) {
                std::snprintf(b, sizeof b, "%.0f", plain);
                out = b;
                return true;
            }
            if (mode == 2 || mode == 3) {
                std::snprintf(b, sizeof b, "%.0f %%", plain / 127.f * 100.f);
                out = b;
                return true;
            }
            if (sync) {
                static const char* divs[] = { "2 bars", "1 bar", "1/2", "1/4", "1/8.", "1/8", "1/8T", "1/16" };
                const int idx = std::clamp((int)(plain / 127.f * 7.99f), 0, 7);
                out = divs[idx];
                return true;
            }
            const float hz = 0.035f * std::exp2(std::clamp(plain, 0.f, 127.f) / 127.f * 8.f);
            if (hz < 1.f) std::snprintf(b, sizeof b, "%.2f Hz", hz);
            else std::snprintf(b, sizeof b, "%.1f Hz", hz);
            out = b;
            return true;
        }
        case kMix:
        case kFeedback:
        case kScreech:
        case kSpread:
        case kDrift: case kHowl: case kSlip: case kInvert: case kGhost: case kCrush:
            std::snprintf(b, sizeof b, "%.0f %%", plain / 127.f * 100.f);
            out = b;
            return true;
        case kPoles:
            std::snprintf(b, sizeof b, "%d", polesOf(plain));
            out = b;
            return true;
        case kShape: {
            const float s = std::clamp(plain, 0.f, 127.f) / 127.f;
            out = s < 0.2f ? "Saw" : s < 0.45f ? "Tri" : s < 0.75f ? "Sine" : "Square";
            return true;
        }
        case kAttack: {
            const float ms = 1.5f + std::pow(std::clamp(plain, 0.f, 127.f) / 127.f, 2.f) * 450.f;
            if (ms < 100.f) std::snprintf(b, sizeof b, "%.0f ms", ms);
            else std::snprintf(b, sizeof b, "%.2f s", ms / 1000.f);
            out = b;
            return true;
        }
        case kExpression:
            std::snprintf(b, sizeof b, "%.0f", plain);
            out = b;
            return true;
        default:
            return false;
        }
    }

private:
    void addPrograms()
    {
        auto add = [&](const char* name, std::initializer_list<ProgOverride> o) {
            addProgram(name, programFrom(o));
        };
        add("Init", {});
        add("Slow Hand", { { kAction, 30 }, { kPoles, 32 }, { kMix, 110 }, { kFeedback, 22 }, { kScreech, 58 } });
        add("Four Pole", { { kPoles, 8 }, { kAction, 86 }, { kFeedback, 18 }, { kMix, 92 }, { kShape, 40 } });
        add("Jet", { { kAction, 102 }, { kPoles, 24 }, { kFeedback, 52 }, { kMix, 108 } });
        add("Thirty Two", { { kPoles, 127 }, { kAction, 42 }, { kFeedback, 40 }, { kMix, 112 }, { kScreech, 96 } });
        add("Manual", { { kMode, 1 }, { kAction, 72 }, { kPoles, 48 }, { kFeedback, 56 }, { kMix, 100 } });
        add("Pick Up", { { kMode, 2 }, { kAction, 108 }, { kAttack, 10 }, { kPoles, 28 }, { kFeedback, 30 } });
        add("Fall Down", { { kMode, 3 }, { kAction, 96 }, { kAttack, 18 }, { kPoles, 36 }, { kFeedback, 34 } });
        add("Ringing", { { kFeedback, 108 }, { kPoles, 20 }, { kAction, 64 }, { kMix, 78 }, { kScreech, 70 } });
        add("Laser", { { kScreech, 127 }, { kAction, 98 }, { kPoles, 56 }, { kShape, 110 }, { kFeedback, 44 } });
        add("Sawtooth", { { kShape, 6 }, { kAction, 52 }, { kPoles, 24 }, { kFeedback, 26 } });
        add("Wide", { { kSpread, 115 }, { kPoles, 28 }, { kAction, 70 }, { kMix, 104 }, { kFeedback, 28 } });
        add("Bent: Drift", { { kBend, 1 }, { kDrift, 90 }, { kAction, 60 }, { kPoles, 20 } });
        add("Bent: Howl", { { kBend, 1 }, { kHowl, 100 }, { kFeedback, 80 }, { kRoute, 2 }, { kPoles, 24 } });
        add("Bent: Ghost", { { kBend, 1 }, { kGhost, 110 }, { kPoles, 16 }, { kAction, 48 }, { kMix, 96 } });
        add("Bent: Slip", { { kBend, 1 }, { kSlip, 110 }, { kCrush, 36 }, { kPoles, 80 }, { kFeedback, 40 } });
    }

    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo i;
        i.name = "Hauntz";
        i.vendor = "GreasyCratez";
        i.uniqueId = MPC_FOURCC('H', 'n', 't', 'z');
        i.version = 101;
        i.isInstrument = false;
        i.numInputs = 2;
        i.numOutputs = 2;
        i.tailSamples = 24000;
        return i;
    }

    Engine engine_;
    double fs_ = 48000.0;
    std::atomic<double> pendingFs_{ 0.0 };
    std::atomic<bool> resetPending_{ true };
};

GC_PLUGIN_ENTRY(Hauntz)
