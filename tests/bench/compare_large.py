"""Build a program of a million lines with Joy, Go, Rust and Blood: from zero, and after a change of one line (Linux).

The program is the one for which Blood publishes its own numbers: benches/compile-scale of
https://github.com/anomalyco/blood-benchmarks (MIT licence). Its gen_matrix.py writes it for Blood, Rust and Go:
50 packages in a chain, 4,500 files, 94,706 functions on 64-bit integers. gen_joy() below writes the same for Joy.

Steps:
- zero: a debug build with no cache of the program. The parts that a compiler keeps for all programs stay: the
  standard library of Go. Rust and Blood bring theirs already built.
- leaf, mid: one number in one function changes, in the last package of the chain or in the middle one. Then a
  debug build, which may use what the last build left behind.
- check leaf, check mid: the same change, but the compiler only looks for errors. Go has no such command.

Every built program runs, and the four must print the same number. In each session a step runs --runs times per
compiler, or once if it is a build from zero that takes over 5 s. The result is the median of all sessions. Joy keeps
nothing between builds, so all its builds are from zero.

The tools are in ~/joy-tools/large: blood/, rust/, go/, llvm/ (clang and lld, which Blood needs) and
blood-benchmarks/. Work files: ~/joy-tools/large/work. Results: build/compare/large.json and large.md.
compare_large.json, next to this script, is the large.json of the numbers on site/comparison.md.

Run: python3 tests/bench/compare_large.py --joy <joy for Linux> [--runs 3] [--scale large] [--only joy,go]
The scale medium is the same program with 10 packages and 35,600 lines. gen_matrix.py also has a scale small, which has
another form that gen_joy() does not write.
"""

import argparse
import json
import os
import pathlib
import re
import shutil
import statistics
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
TOOLS = pathlib.Path.home() / "joy-tools" / "large"
WORK = TOOLS / "work"
RESULTS = ROOT / "build" / "compare"
SUITE = TOOLS / "blood-benchmarks" / "benches" / "compile-scale"
LLVM = TOOLS / "llvm" / "usr" / "lib"
sys.path.insert(0, str(SUITE))
import gen_matrix as gm

STEPS = ["zero", "leaf", "mid", "check leaf", "check mid"]
ARMS = ["joy", "go", "rust", "blood"]


# ---------- the program in Joy ----------

def joy_body(i, j, k, n_lines):
    """The lines of one function, from the Rust ones."""
    out = []
    for line in gm.fn_body_steps(i, j, k, n_lines, "rust"):
        line = re.sub(r"(\d)u64", r"\1", line)
        line = re.sub(r"(\w+)\.wrapping_(add|mul)\((.*)\)", lambda m: f"{m[1]} {'+' if m[2] == 'add' else '*'} ({m[3]})", line)
        line = re.sub(r"\((\w+)\)", r"\1", line)
        out.append(re.sub(r"let (\w): u64 =", r"\1: u64 =", line))
    out[-1] = "    return " + out[-1].strip() + ";"
    return out


def gen_joy(root, cfg):
    """The program of gen_matrix.gen_rust for Joy: a folder per package, a file per module of Rust."""
    packages, files, functions, tests = (cfg[k] for k in ("packages", "files_per_pkg", "fns_per_file", "tests_per_pkg"))
    mid = packages // 2
    for i in range(packages):
        prev = gm.pkg_name(i - 1)
        for j in range(files):
            o = []
            if j == 0:
                if i > 0:
                    o.append(f'{prev} :: #import "../{prev}";')
                if i == mid:
                    o.append("// EDIT_COMMENT_MARKER")
                if i == 0:
                    o += ["lcg_step :: (x: u64) -> u64 #wrap { return (x * 1664525 + 1013904223) % 65536; }",
                          "lcg_n :: (seed: u64, n: u64) -> u64 {",
                          "    v: u64 = seed % 65536;",
                          "    idx: u64 = 0;",
                          "    while idx < n { v = lcg_step(v); idx += 1; }",
                          "    return v;",
                          "}",
                          "tri :: (n: u64) -> u64 #wrap { return (n * (n + 1)) / 2; }",
                          "mix2 :: (a: u64, b: u64) -> u64 #wrap { return (a * 31 + b * 17) % 65536; }",
                          "fold_sum :: (seed: u64) -> u64 { return mix2(lcg_n(seed, 64), tri(seed + 10)); }"]
                else:
                    o.append(f"fold_sum :: (seed: u64) -> u64 {{ return {prev}.fold_sum(seed); }}")
                o += ["edit_kernel :: (x: u64) -> u64 #wrap {",
                      f"    salt: u64 = {gm.BASE_BODY_SALT}; // EDIT_BODY_MARKER",
                      "    return x * 6364136223846793005 + salt;",
                      "}"]
                salt = gm.BASE_SIG_SALT + (0 if i == mid else i)
                o.append(f"sig_probe :: (x: u64) -> u64 #wrap {{ return (x & {gm.MASK30}) + {salt}; }}")
            for k in range(1, functions):
                o += [f"w_{j:02d}_{k:02d} :: (x: u64) -> u64 #wrap {{", *joy_body(i, j, k, gm.n_body_lines(k, cfg)), "}"]
            o += [f"f_{j:02d}_eval :: (x: u64) -> u64 #wrap {{", "    acc: u64 = x;"]
            if j == 0:
                o.append("    acc = acc ^ edit_kernel(x);")
            o += [f"    acc = acc ^ w_{j:02d}_{k:02d}(acc + {k});" for k in range(1, functions)]
            o += ["    return acc;", "}"]
            if j == 0:
                o.append("entry :: (x: u64) -> u64 {")
                if i > 0:
                    o += [f"    acc: u64 = {prev}.entry(x);", f"    sp: u64 = {prev}.sig_probe(acc);", "    acc = acc ^ sp;"]
                else:
                    o.append("    acc: u64 = x;")
                o += [f"    acc = acc ^ f_{f:02d}_eval(acc);" for f in range(files)]
                o += ["    return acc;", "}"]
                for m in range(tests):
                    seed = i * tests + m + 1
                    more = " && (edit_kernel(0) & 1) == 1" if m == 0 else ""
                    o.append(f'{gm.test_name(i, m, packages, "rust")} :: () @test '
                             f'{{ assert(fold_sum({seed}) == {gm.lcg_expected(seed)}{more}, "fold_sum"); }}')
            gm.write_text(root / gm.pkg_name(i) / f"f{j:02d}.joy", "\n".join(o) + "\n")
    last = gm.pkg_name(packages - 1)
    gm.write_text(root / "app.joy", "\n".join([
        f'{last} :: #import "{last}";', "run :: () {", f"    a: u64 = {last}.entry({gm.INIT_SEED});",
        f"    b: u64 = {last}.sig_probe(a);", "    v: u64 = a ^ b;", '    print("%\\n", v);', "}",
        "main :: () -> s64 { run(); return 0; }"]) + "\n")


# ---------- the compilers ----------

def commands(arm, joy):
    """The build and the check of one compiler, in the folder of its program."""
    return {
        "joy": ([joy, "build", "-o", "app", "app.joy"], [joy, "check", "app.joy"]),
        "go": ([str(TOOLS / "go" / "bin" / "go"), "build", "-gcflags=all=-N -l", "-o", "app", "./cmd/app"], None),
        "rust": (["cargo", "build", "--quiet", "--offline", "--bin", "app"], ["cargo", "check", "--quiet", "--offline", "--workspace"]),
        "blood": (["blood", "build", "--dev", "app.main", "-o", "app.out"], ["blood", "check"]),
    }[arm]


def environment(arm, cache):
    """Only what the compiler needs, with all its caches in the folder cache."""
    e = {"HOME": str(cache / "home"), "LC_ALL": "C", "PATH": "/usr/bin:/bin"}
    if arm == "go":
        e.update(GOCACHE=str(cache / "go"), GOPATH=str(cache / "gopath"), GOTOOLCHAIN="local", GOFLAGS="", GOTELEMETRY="off")
    if arm == "rust":
        e.update(CARGO_HOME=str(cache / "cargo"), CARGO_TARGET_DIR=str(cache / "target"))
        e["PATH"] = f"{TOOLS / 'rust' / 'bin'}:{e['PATH']}"
    if arm == "blood":
        e.update(BLOOD_CACHE_DIR=str(cache / "blood"), BLOOD_OBJ_CACHE=str(cache / "objects"),
                 LD_LIBRARY_PATH=f"{LLVM / 'x86_64-linux-gnu'}:{LLVM / 'llvm-23' / 'lib'}")
        e["PATH"] = f"{TOOLS / 'blood'}:{LLVM / 'llvm-23' / 'bin'}:{e['PATH']}"
    return e


def program(arm, folder):
    if arm == "rust":
        return folder.parent / f"{arm}-cache" / "target" / "debug" / "app"
    return folder / ("app.out" if arm == "blood" else "app")


def empty_cache(arm, folder, cache, warm):
    """No cache of the program: a new cache folder, for Go with its standard library, and no store of Blood."""
    for p in (cache, folder / ".blood"):
        if p.exists():
            shutil.rmtree(p)
    (cache / "home").mkdir(parents=True)
    if arm == "go":
        shutil.copytree(warm, cache / "go")


def warm_go(joy):
    """A Go cache with only the standard library, from a program that imports only fmt."""
    warm = WORK / "go-warm"
    if warm.exists():
        return warm
    d = WORK / "go-prime"
    gm.write_text(d / "go.mod", "module prime\n\ngo 1.24\n")
    gm.write_text(d / "cmd" / "app" / "main.go", 'package main\n\nimport "fmt"\n\nfunc main() { fmt.Println("prime") }\n')
    cache = WORK / "go-prime-cache"
    measure(commands("go", joy)[0], d, environment("go", cache))
    shutil.copytree(cache / "go", warm)
    return warm


def measure(command, folder, env):
    """Seconds, and the most memory in MB that one process of the build had."""
    with open(WORK / "output.txt", "w+b") as out:
        start = time.perf_counter()
        p = subprocess.Popen(command, cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=out)
        _, status, usage = os.wait4(p.pid, 0)
        seconds = time.perf_counter() - start
        p.returncode = os.waitstatus_to_exitcode(status)
        if p.returncode != 0:
            out.seek(0)
            raise SystemExit(f"{' '.join(command)}: exit {p.returncode}\n{out.read().decode('utf-8', 'replace')[-1500:]}")
    return round(seconds, 4), round(usage.ru_maxrss / 1024, 1)


# ---------- the steps ----------

def edit(arm, folder, package, salt):
    """Changes the number in edit_kernel, in the first file of a package."""
    name = {"joy": "f00.joy", "go": "f00.go", "rust": "src/lib.rs", "blood": "src/f00.blood"}[arm]
    f = folder / package / name
    text, n = re.subn(r"\d+((?:u64)?\)?;? // EDIT_BODY_MARKER)", rf"{salt}\1", f.read_text(encoding="utf-8"), count=1)
    assert n == 1, f
    f.write_text(text, encoding="utf-8")


def run_arm(arm, scale, joy, runs, warm, session, printed):
    """All steps of one compiler in one session. printed collects what the programs print, by step and run."""
    folder = WORK / scale / arm
    cache = WORK / scale / f"{arm}-cache"
    env = environment(arm, cache)
    build, check = commands(arm, joy)
    cfg = gm.SCALES[scale]
    places = {"leaf": gm.pkg_name(cfg["packages"] - 1), "mid": gm.pkg_name(cfg["packages"] // 2)}
    out = {}

    def ran(key):
        got = subprocess.run([str(program(arm, folder))], capture_output=True, text=True, check=True).stdout.strip()
        if printed.setdefault(key, got) != got:
            raise SystemExit(f"{arm}, {key}: printed {got}, not {printed[key]}")

    for place in places.values():
        edit(arm, folder, place, gm.BASE_BODY_SALT)
    empty_cache(arm, folder, cache, warm)
    out["zero"] = [measure(build, folder, env)]
    if out["zero"][0][0] < 5:       # a short build: the first one, which reads new files, does not count
        out["zero"] = []
        for _ in range(runs):
            empty_cache(arm, folder, cache, warm)
            out["zero"].append(measure(build, folder, env))
    ran("zero")
    salt = 200001 + session * 1000
    for step in STEPS[1:]:
        command = check if step.startswith("check") else build
        if command is None:
            continue
        out[step] = []
        if step == "check leaf":
            measure(check, folder, env)
        # The first run after another kind of step does not count.
        for r in range(runs + 1):
            salt += 2
            edit(arm, folder, places[step.split()[-1]], salt)
            result = measure(command, folder, env)
            if command is build:
                ran(f"{step} {salt}")
            if r > 0:
                out[step].append(result)
    return out


def table(raw, scale):
    """The medians as a Markdown table, fastest build from zero first."""
    def value(arm, step, i):
        got = [x[i] for s in raw["sessions"] for x in s.get(f"{scale}/{arm}", {}).get(step, [])]
        return statistics.median(got) if got else None

    def shown(arm, step):
        v = value(arm, step, 0)
        return "-" if v is None else f"{v:.2f} s"
    arms = sorted({k.split("/")[1] for s in raw["sessions"] for k in s}, key=lambda a: value(a, "zero", 0))
    rows = [f"{scale}: {raw['lines'][scale]}", "", "| Compiler | " + " | ".join(STEPS) + " | Memory |", "|---|" + "---:|" * (len(STEPS) + 1)]
    rows += [f"| {a} | " + " | ".join(shown(a, s) for s in STEPS) + f" | {value(a, 'zero', 1):,.0f} MB |" for a in arms]
    return "\n".join(rows) + "\n"


def versions(joy):
    def first(*c, **kw):
        return subprocess.run([str(x) for x in c], capture_output=True, text=True, **kw).stdout.strip().split("\n")[0]
    return {"joy": first("sha256sum", joy).split()[0], "go": first(TOOLS / "go" / "bin" / "go", "version"),
            "rust": first(TOOLS / "rust" / "bin" / "rustc", "--version"), "blood": first(TOOLS / "blood" / "blood", "--version"),
            "blood-benchmarks": first("git", "-C", TOOLS / "blood-benchmarks", "rev-parse", "HEAD"),
            "cpu": first("sh", "-c", "grep -m1 'model name' /proc/cpuinfo | cut -d: -f2"), "threads": os.cpu_count(),
            "system": first("uname", "-sr")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--joy", required=True)
    ap.add_argument("--sessions", type=int, default=3)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--scale", default="medium,large")
    ap.add_argument("--only", default=",".join(ARMS))
    a = ap.parse_args()
    if not set(a.scale.split(",")) <= {"medium", "large"}:
        ap.error("--scale: medium, large or medium,large")
    joy = str(pathlib.Path(a.joy).resolve())
    arms = [x for x in ARMS if x in a.only.split(",")]
    WORK.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    raw = {"date": time.strftime("%Y-%m-%d"), "versions": versions(joy), "lines": {}, "sessions": [{} for _ in range(a.sessions)]}
    for scale in a.scale.split(","):
        gm.generate_scale(scale, WORK / scale, ["go", "rust", "blood"])
        gen_joy(WORK / scale / "joy", gm.SCALES[scale])
        ends = {"joy": "*.joy", "go": "*.go", "rust": "*.rs", "blood": "src/*.blood"}
        raw["lines"][scale] = {arm: sum(f.read_bytes().count(b"\n") for f in (WORK / scale / arm).rglob(ends[arm])) for arm in arms}
        warm = warm_go(joy)
        for s in range(a.sessions):
            printed = {}
            turn = s % len(arms)
            for arm in arms[turn:] + arms[:turn]:
                r = run_arm(arm, scale, joy, a.runs, warm, s, printed)
                raw["sessions"][s][f"{scale}/{arm}"] = r
                print(f"session {s + 1} {scale:6} {arm:5} " + "  ".join(
                    f"{k} {statistics.median(x[0] for x in v):.3f}" for k, v in r.items()), flush=True)
                (RESULTS / "large.json").write_text(json.dumps(raw, indent=1), encoding="utf-8")
    text = "\n".join(table(raw, scale) for scale in a.scale.split(","))
    (RESULTS / "large.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
