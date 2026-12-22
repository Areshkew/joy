# build_joy1.py: builds joy1.exe from src/boot0/ and src/joy1/.
#
# Usage:
#     py bootstrap/build_joy1.py [--compiler build/joy0.exe] [--out build/joy1]
#                                [--fasm <path to FASM.EXE>]
#
# The compiler (joy0, or a joy1 for a self-build) turns the Joy-0 source
# into <out>.asm; fasm makes <out>.exe. Both compilers take the same list
# of files. The PE time stamp and checksum are set to 0, as for the seed.
# On Linux the programs have no ".exe".

import argparse
import pathlib
import subprocess
import sys

from build_seed import FASM, exe_name, fasm_command, zero_pe_stamp

ROOT = pathlib.Path(__file__).resolve().parent.parent


# The source files of joy1, relative to the project root, in a fixed order.
def source_files():
    files = sorted((ROOT / "src" / "boot0").glob("*.joy")) + sorted((ROOT / "src" / "joy1").glob("*.joy"))
    return [f.relative_to(ROOT).as_posix() for f in files]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--compiler", default=exe_name("build/joy0"))
    parser.add_argument("--out", default="build/joy1")
    parser.add_argument("--fasm", default=str(FASM))
    args = parser.parse_args()

    asm = args.out + ".asm"
    exe = ROOT / exe_name(args.out)
    exe.parent.mkdir(exist_ok=True)
    result = subprocess.run([str(ROOT / args.compiler), asm] + source_files(), cwd=ROOT)
    if result.returncode != 0:
        return result.returncode
    result = subprocess.run(fasm_command(args.fasm, ROOT / asm, exe), cwd=ROOT, capture_output=True)
    if result.returncode != 0:
        sys.stdout.write(result.stdout.decode("ascii", "replace"))
        return result.returncode
    return zero_pe_stamp(exe)


if __name__ == "__main__":
    sys.exit(main())
