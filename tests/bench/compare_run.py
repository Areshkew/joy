"""Run ten small programs in Joy, C, Rust, Go and Blood, and compare their times (Linux).

The programs are in tests/bench/run/, each with the same algorithm in every language and no code of others:

- nbody, spectral, mandelbrot, matrix: calculations with f64
- fannkuch, sort, map: arrays of whole numbers
- sha256, words: bytes
- trees: many small blocks of memory

Every language makes its fastest program for each x86-64 processor, so with nothing newer than SSE2. The checks for an
index out of range stay in where the language has them: in Joy, Rust, Go and Blood. Blood also checks for overflow. The
library that Blood adds to a program is made for x86-64-v3, and there is no other.

The programs of one row must print the same. In each round every program runs once, each round in another order. The
result is the median of all rounds, with the start of the program in it.

The tools are those of compare_large.py, in ~/joy-tools/large. Work files: ~/joy-tools/large/run. Results:
build/compare/run.json and run.md. compare_run.json, next to this script, is the run.json of the numbers on
site/comparison.md.

Run: python3 tests/bench/compare_run.py --joy <joy for Linux> [--rounds 15] [--only joy,c] [--programs nbody,sort]
"""

import argparse
import json
import os
import pathlib
import shutil
import statistics
import subprocess
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tests" / "bench" / "run"
TOOLS = pathlib.Path.home() / "joy-tools" / "large"
WORK = TOOLS / "run"
RESULTS = ROOT / "build" / "compare"
LLVM = TOOLS / "llvm" / "usr" / "lib"

# The programs, and a size for which C needs 0.05 to 0.5 seconds.
PROGRAMS = {"nbody": 3000000, "spectral": 1500, "mandelbrot": 1000, "matrix": 700, "fannkuch": 10, "sort": 3000000,
            "map": 2000000, "sha256": 100, "words": 40, "trees": 16}
ARMS = {"joy": "joy", "c": "c", "rust": "rs", "go": "go", "blood": "blood"}


def build(arm, name, joy):
    """Builds one program. Returns its path."""
    folder = WORK / arm / name
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    source = folder / f"{name}.{ARMS[arm]}"
    shutil.copy(SOURCE / source.name, source)
    out = folder / "program"
    env = {"HOME": str(WORK / "home"), "LC_ALL": "C", "PATH": "/usr/bin:/bin"}
    if arm == "joy":
        steps = [[joy, "build", "--optimize", "-o", out, source]]
    elif arm == "c":
        env["LD_LIBRARY_PATH"] = f"{LLVM / 'x86_64-linux-gnu'}:{LLVM / 'llvm-23' / 'lib'}"
        steps = [[LLVM / "llvm-23" / "bin" / "clang", "-O2", "-march=x86-64", "-o", out, source, "-lm"]]
    elif arm == "rust":
        steps = [[TOOLS / "rust" / "bin" / "rustc", "--edition", "2021", "-C", "opt-level=3", "-C", "target-cpu=x86-64", "-o", out, source]]
    elif arm == "go":
        env.update(GOCACHE=str(WORK / "go-cache"), GOPATH=str(WORK / "gopath"), GOTOOLCHAIN="local", GOTELEMETRY="off", GOAMD64="v1")
        steps = [[TOOLS / "go" / "bin" / "go", "build", "-o", out, source]]
    else:
        (folder / "package.blood").write_text(f'Package {{\n    name: "{name}"\n    src: "."\n    entry: "{name}.main"\n    deps: []\n}}\n')
        env.update(BLOOD_CACHE_DIR=str(WORK / "blood-cache"), BLOOD_OBJ_CACHE=str(WORK / "blood-objects"), BLOOD_CPU="x86-64",
                   LD_LIBRARY_PATH=f"{LLVM / 'x86_64-linux-gnu'}:{LLVM / 'llvm-23' / 'lib'}")
        env["PATH"] = f"{TOOLS / 'blood'}:{LLVM / 'llvm-23' / 'bin'}:{env['PATH']}"
        steps = [["blood", "load", "."], ["blood", "build", "--release", f"{name}.main", "-o", out]]
    (WORK / "home").mkdir(exist_ok=True)
    for s in steps:
        r = subprocess.run([str(x) for x in s], cwd=folder, env=env, capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit(f"{arm} {name}: exit {r.returncode}\n{(r.stdout + r.stderr)[-3000:]}")
    return out


def measure(program, size):
    """Seconds and output of one run."""
    start = time.perf_counter()
    r = subprocess.run([str(program), str(size)], capture_output=True, text=True, env={"PATH": "/usr/bin:/bin"})
    seconds = time.perf_counter() - start
    if r.returncode != 0:
        raise SystemExit(f"{program}: exit {r.returncode}\n{r.stderr[-1500:]}")
    return seconds, r.stdout.split()


def versions(joy):
    def first(*c, **kw):
        return subprocess.run([str(x) for x in c], capture_output=True, text=True, **kw).stdout.strip().split("\n")[0]
    env = {"LD_LIBRARY_PATH": f"{LLVM / 'x86_64-linux-gnu'}:{LLVM / 'llvm-23' / 'lib'}"}
    return {"joy": first("sha256sum", joy).split()[0], "c": first(LLVM / "llvm-23" / "bin" / "clang", "--version", env=env),
            "rust": first(TOOLS / "rust" / "bin" / "rustc", "--version"), "go": first(TOOLS / "go" / "bin" / "go", "version"),
            "blood": first(TOOLS / "blood" / "blood", "--version"),
            "cpu": first("sh", "-c", "grep -m1 'model name' /proc/cpuinfo | cut -d: -f2"), "system": first("uname", "-sr")}


def table(raw):
    """The medians in milliseconds as a Markdown table."""
    arms = list(raw["times"])
    rows = ["| Program | " + " | ".join(arms) + " |", "|---|" + "---:|" * len(arms)]
    for p in raw["programs"]:
        rows.append(f"| `{p}` | " + " | ".join(f"{1000 * statistics.median(raw['times'][a][p]):.0f} ms" for a in arms) + " |")
    if "c" in arms:
        def times_c(a):
            return statistics.geometric_mean(statistics.median(raw["times"][a][p]) / statistics.median(raw["times"]["c"][p]) for p in raw["programs"])
        rows.append("| All, C = 1 | " + " | ".join(f"{times_c(a):.2f}" for a in arms) + " |")
    return "\n".join(rows) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--joy", required=True)
    ap.add_argument("--rounds", type=int, default=15)
    ap.add_argument("--only", default=",".join(ARMS))
    ap.add_argument("--programs", default=",".join(PROGRAMS))
    a = ap.parse_args()
    joy = str(pathlib.Path(a.joy).resolve())
    arms = [x for x in ARMS if x in a.only.split(",")]
    names = [x for x in PROGRAMS if x in a.programs.split(",")]
    WORK.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    jobs = [(arm, p, build(arm, p, joy)) for p in names for arm in arms]
    raw = {"date": time.strftime("%Y-%m-%d"), "versions": versions(joy), "programs": {p: PROGRAMS[p] for p in names},
           "bytes": {arm: {p: os.path.getsize(out) for x, p, out in jobs if x == arm} for arm in arms},
           "times": {arm: {p: [] for p in names} for arm in arms}}
    printed = {}
    for r in range(a.rounds):
        turn = r * 7 % len(jobs)
        for arm, p, out in jobs[turn:] + jobs[:turn]:
            seconds, text = measure(out, PROGRAMS[p])
            if printed.setdefault(p, text) != text:
                raise SystemExit(f"{arm} {p}: printed {text}, not {printed[p]}")
            raw["times"][arm][p].append(round(seconds, 4))
    (RESULTS / "run.json").write_text(json.dumps(raw, indent=1), encoding="utf-8")
    (RESULTS / "run.md").write_text(table(raw), encoding="utf-8")
    print(table(raw))


if __name__ == "__main__":
    main()
