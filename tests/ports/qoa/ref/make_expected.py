"""Builds ref/driver.c with tcc into tests/work/ports-ref/qoa, runs it on
the reference qoa.h, hashes the .qoa and decoded .raw files with Python's
hashlib, and writes expected.txt in the port folder.

Usage: py tests/ports/qoa/ref/make_expected.py
"""

import hashlib
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
PORT = HERE.parent
ROOT = PORT.parents[2]
WORK = ROOT / "tests" / "work" / "ports-ref" / "qoa"
TCC = pathlib.Path(r"F:\01 Development\joy-tools\tcc\tcc\tcc.exe")
DRIVER = HERE / "driver.c"


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    exe = WORK / "driver.exe"
    p = subprocess.run([str(TCC), str(DRIVER), "-o", str(exe)], cwd=WORK, capture_output=True)
    if p.returncode != 0:
        sys.stderr.write(p.stdout.decode("utf-8", "replace"))
        sys.stderr.write(p.stderr.decode("utf-8", "replace"))
        return 1
    p = subprocess.run([str(exe)], cwd=WORK, capture_output=True)
    if p.returncode != 0:
        sys.stderr.write(p.stdout.decode("utf-8", "replace"))
        sys.stderr.write(p.stderr.decode("utf-8", "replace"))
        return 1

    spec = (PORT / "spec.md").read_text(encoding="utf-8")
    m = re.search(r"^Tests: (\d+)$", spec, re.M)
    if not m:
        sys.stderr.write("spec.md has no 'Tests: N' line\n")
        return 1
    tests = int(m.group(1))

    lines = []
    for line in (WORK / "signals.txt").read_text(encoding="ascii").splitlines():
        parts = line.split()
        if not parts:
            continue
        name = parts[0]
        channels, samplerate, samples, enc_size, dec_channels, dec_samples = map(int, parts[1:7])
        if dec_channels != channels:
            raise SystemExit(f"{name}: decoded channels {dec_channels} != {channels}")
        if dec_samples != samples:
            raise SystemExit(f"{name}: decoded samples {dec_samples} != {samples}")
        enc = (WORK / f"{name}.qoa").read_bytes()
        raw = (WORK / f"{name}.raw").read_bytes()
        if len(enc) != enc_size:
            raise SystemExit(f"{name}: encoded size {len(enc)} != {enc_size}")
        if len(raw) != dec_samples * channels * 2:
            raise SystemExit(f"{name}: raw size {len(raw)}")
        lines.append(
            f"{name} channels={channels} samplerate={samplerate} samples={samples} "
            f"encoded_size={enc_size} sha256={hashlib.sha256(enc).hexdigest()} "
            f"decoded_samples={dec_samples} decoded_sha256={hashlib.sha256(raw).hexdigest()}"
        )
    lines.append(f"qoa: {tests} tests passed")
    text = "\n".join(lines) + "\n"
    (PORT / "expected.txt").write_text(text, encoding="utf-8", newline="\n")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())