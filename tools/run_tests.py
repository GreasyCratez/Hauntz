#!/usr/bin/env python3
"""Build and run tests/dsp_test.cpp with the SDK's zig."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
SDK = os.path.abspath(os.environ.get("MPC_SDK") or os.path.join(PROJ, "..", ".."))


def compiler():
    for py in (os.path.join(SDK, ".sdk-tools", "zigenv", "Scripts", "python.exe"),
               os.path.join(SDK, ".sdk-tools", "zigenv", "bin", "python")):
        if os.path.isfile(py):
            return [py, "-m", "ziglang", "c++"]
    sys.exit("No zig in %s/.sdk-tools" % SDK)


def main():
    cxx = compiler()
    os.makedirs(os.path.join(PROJ, "build"), exist_ok=True)
    exe = os.path.join(PROJ, "build", "dsp_test" + (".exe" if os.name == "nt" else ""))
    subprocess.check_call(cxx + ["-std=c++17", "-O2", "-Wall", "-Wextra", "-Wshadow", "-Werror",
                                 "-I" + os.path.join(PROJ, "src"),
                                 os.path.join(PROJ, "tests", "dsp_test.cpp"), "-o", exe])
    r = subprocess.call([exe])
    if r:
        sys.exit(r)


if __name__ == "__main__":
    main()
