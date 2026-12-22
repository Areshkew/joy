# build_seed.py: builds the seed compiler joy0.exe (joy0 on Linux) from
# src/seed/.
#
# Usage:
#     py bootstrap/build_seed.py [--fasm <path to FASM.EXE>]
#
# The default fasm path is ../joy-tools/fasm/FASM.EXE, next to the project.
# Output: build/joy0.exe. fasm writes the PE time stamp from the clock, and a
# checksum that includes it, so this script sets both to 0; the same source
# then always gives the same bytes (docs/plan/bootstrap.md, "The assembler").
# FASM.EXE must have the SHA-256 pinned in bootstrap/fasm.sha256 (TOOL-1).
# On Linux fasm is ../joy-tools/fasm/fasm, and src/seed/linux.asm makes the
# Linux program (docs/plan/bootstrap.md, "The chain on Linux x64").

import argparse
import hashlib
import pathlib
import struct
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LINUX = sys.platform == "linux"
FASM = ROOT.parent / "joy-tools" / "fasm" / ("fasm" if LINUX else "FASM.EXE")


# The name of a program on this system.
def exe_name(name):
    return name if LINUX else name + ".exe"


# The command that makes the program out of the fasm text asm.
def fasm_command(fasm, asm, out):
    if LINUX:
        return [str(fasm), "-m", "262144", "-d", f"PROGRAM='{asm}'", str(ROOT / "src" / "seed" / "linux.asm"), str(out)]
    return [str(fasm), str(asm), str(out)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fasm", default=str(FASM))
    args = parser.parse_args()

    pinned = (ROOT / "bootstrap" / "fasm.sha256").read_text().splitlines()[LINUX].split()[0]
    got = hashlib.sha256(pathlib.Path(args.fasm).read_bytes()).hexdigest()
    if got != pinned:
        print(f"{args.fasm}: SHA-256 {got}, not the pinned {pinned} (bootstrap/fasm.sha256)", file=sys.stderr)
        return 1

    out = ROOT / "build" / exe_name("joy0")
    out.parent.mkdir(exist_ok=True)
    # fasm finds the include files next to joy0.asm when it runs in src/seed.
    result = subprocess.run(fasm_command(args.fasm, "joy0.asm", out), cwd=ROOT / "src" / "seed")
    if result.returncode != 0:
        return result.returncode

    return zero_pe_stamp(out)


# Sets the PE time stamp and checksum of the .exe at path to 0 (a Linux
# program has none) and prints its size and SHA-256. Returns the exit code
# for the build script.
def zero_pe_stamp(path):
    data = bytearray(path.read_bytes())
    if LINUX:
        print(f"{path}  {len(data)} bytes  sha256 {hashlib.sha256(data).hexdigest()}")
        return 0
    pe_offset = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe_offset:pe_offset + 4] != b"PE\0\0":
        print(f"{path}: the output is not a PE file", file=sys.stderr)
        return 1
    struct.pack_into("<I", data, pe_offset + 8, 0)    # TimeDateStamp
    struct.pack_into("<I", data, pe_offset + 88, 0)   # CheckSum: fasm computes it
                                                      # with the time stamp in it
    path.write_bytes(data)
    print(f"{path}  {len(data)} bytes  sha256 {hashlib.sha256(data).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
