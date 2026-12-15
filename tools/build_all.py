#!/usr/bin/env python3
"""Hauntz: test, build, skin, both ARM builds, host_sim, zip.

    python tools/build_all.py
    python tools/build_all.py test
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
SDK = os.path.abspath(os.environ.get("MPC_SDK") or os.path.join(PROJ, "..", ".."))
NAME = "Hauntz"
SLUG = "hauntz"


def step(title, cmd, cwd=None):
    print("== " + title, flush=True)
    r = subprocess.call(cmd, cwd=cwd)
    if r != 0:
        sys.exit("FAILED: " + title)


def main():
    if not os.path.isfile(os.path.join(SDK, "tools", "build.py")):
        sys.exit("No MPC Plugin SDK at %s. Set MPC_SDK." % SDK)
    step("DSP tests", [sys.executable, os.path.join(HERE, "run_tests.py")])
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        return
    build = [sys.executable, os.path.join(SDK, "tools", "build.py"), PROJ]
    shutil.rmtree(os.path.join(PROJ, "skins"), ignore_errors=True)
    step("native build (parameter list for the skin)", build + ["--target", "native"])
    step("skin", [sys.executable, os.path.join(HERE, "make_skin.py"),
                  os.path.join(PROJ, "build", "params.json"), os.path.join(PROJ, "skins"),
                  "--preview", os.path.join(PROJ, "docs", "skin-preview")])
    step("LED glow", [sys.executable, os.path.join(HERE, "led_glow.py"), os.path.join(PROJ, "skins"),
                      "--preview", os.path.join(PROJ, "docs", "skin-preview"),
                      "--stamp", os.path.join(PROJ, "build", "led_glow.stamp")])
    step("native + arm32 + arm64, validate", build)
    ext = ".dll" if os.name == "nt" else (".dylib" if sys.platform == "darwin" else ".so")
    host = os.path.join(SDK, ".sdk-tools", "host_sim" + (".exe" if os.name == "nt" else ""))
    step("host_sim", [host, os.path.join(PROJ, "build", "native", SLUG + ext), "test",
                      "--wav", os.path.join(PROJ, "build", "test.wav")])
    shutil.rmtree(os.path.join(PROJ, "dist"), ignore_errors=True)
    step("package", [sys.executable, os.path.join(SDK, "tools", "package.py"), PROJ,
                     "--out", os.path.join(PROJ, "dist")])
    print("\nOutput: " + os.path.join(PROJ, "build", "GreasyCratez - VST - " + NAME))


if __name__ == "__main__":
    main()
