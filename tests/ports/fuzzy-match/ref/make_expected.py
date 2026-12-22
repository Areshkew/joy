"""Build ref/driver.c with tcc and write this port's expected.txt."""

import pathlib
import subprocess
import sys

REF_DIR = pathlib.Path(__file__).resolve().parent
PORT = REF_DIR.parent
ROOT = PORT.parents[2]                  # .../joy
DEVELOPMENT = ROOT.parent               # .../01 Development
TCC = DEVELOPMENT / "joy-tools" / "tcc" / "tcc" / "tcc.exe"
C_REF = DEVELOPMENT / "joy-ref" / "c-ref" / "philj56__fuzzy-match"
WORK = ROOT / "tests" / "work" / "ports-ref" / "fuzzy-match"


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    exe = WORK / "driver.exe"
    cmd = [
        str(TCC), "-I", str(C_REF), "-o", str(exe),
        str(REF_DIR / "driver.c"),
    ]
    subprocess.run(cmd, check=True)
    p = subprocess.run([str(exe)], cwd=PORT, capture_output=True, check=True)
    if p.stderr:
        sys.stderr.buffer.write(p.stderr)
    (PORT / "expected.txt").write_bytes(p.stdout)
    print(f"wrote {PORT / 'expected.txt'} ({len(p.stdout)} bytes)")


if __name__ == "__main__":
    main()