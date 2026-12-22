# joy0_build_run.py: compiles one Joy file with the seed (or joy1),
# assembles it with fasm and runs it, so tests/run_joy0_tests.py can test
# the compilers:
#
#     py tests/run_joy0_tests.py --interp "py tests/joy0_build_run.py"
#     py tests/run_joy0_tests.py --interp "py tests/joy0_build_run.py --compiler build/joy1.exe"
#
# Usage: py tests/joy0_build_run.py [--compiler <exe>] <input.joy>
# The compiler is build/joy0.exe unless --compiler or the environment
# variable JOY0 names another. FASM (default ../joy-tools/fasm/FASM.EXE,
# next to the project) names the assembler. On Linux the names have no
# ".exe" (bootstrap/build_seed.py).
#
# The output files go in the current folder (the runner gives each test
# its own). A compile error passes on joy0's exit code and message. A
# fasm failure exits with 3, so it can never look like a passing test.
# Otherwise the program runs with this script's standard input and output,
# and its exit code is passed on.

import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bootstrap"))
from build_seed import FASM, exe_name, fasm_command


def main():
    args = sys.argv[1:]
    joy0 = os.environ.get("JOY0", str(ROOT / "build" / exe_name("joy0")))
    if args[0] == "--compiler":
        joy0 = args[1]
        args = args[2:]
    source = args[0]
    fasm = os.environ.get("FASM", str(FASM))
    stem = pathlib.Path(source).stem
    asm = pathlib.Path(stem + ".asm").resolve()
    exe = pathlib.Path(exe_name(stem)).resolve()

    result = subprocess.run([joy0, str(asm), source])
    if result.returncode != 0:
        return result.returncode
    result = subprocess.run(fasm_command(fasm, asm, exe), capture_output=True)
    if result.returncode != 0:
        sys.stderr.write(result.stdout.decode("ascii", "replace"))
        sys.stderr.write("joy0_build_run: fasm failed\n")
        return 3
    sys.stdout.flush()
    return subprocess.run([str(exe)]).returncode


if __name__ == "__main__":
    sys.exit(main())
