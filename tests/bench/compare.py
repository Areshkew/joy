"""Build the same two programs with Joy and other compilers, and compare time, memory and size (Windows).

The programs come from gen_bench.py and gen_rivals.py: big100k (6,700 functions, about 100,000 lines) and hello.
Each compiler makes a debug build. The page site/comparison.md shows the results and explains them.

Method:
- Each build runs in a Windows job object. That gives the time from start to end and the most memory that all
  processes of the build had reserved together (peak commit).
- The outputs and local caches are deleted before each build. Shared caches stay warm: Zig's global cache, and for
  Go and Blood a cache with only the standard library.
- Each output runs once per session and must print the right checksum or "Hello, world!".
- hello uses the normal print of each language. For Joy that is tests/bench/hello.joy. Vox has no library with one.
- Three sessions. In each, the row order turns by a third. A row has 3 builds that do not count and 10 that do,
  or 1 and 5 if a build takes over 1 s. The result is the median of all builds that count.

The compilers are in joy-tools/, next to this repository; see rows() for the folders. Work files and TEMP are in
joy-tools/bench-work-compare/. Results: build/compare/raw.json and build/compare/tables.md. compare.json, next to this
script, is the raw.json of the numbers on the page.

Run: py tests/bench/compare.py [--sessions 3] [--only joy,tcc]
Capy runs only when --only names it: its build of big100k reserves over 60 GB of memory.
"""

import argparse
import ctypes
import ctypes.wintypes as wt
import hashlib
import json
import os
import pathlib
import shutil
import statistics
import subprocess
import time

import gen_rivals
from gen_bench import OUT as SRC

JOY = pathlib.Path(__file__).resolve().parents[2]
TOOLS = JOY.parent / "joy-tools"
WORK = TOOLS / "bench-work-compare"
RESULTS = JOY / "build" / "compare"
GO_WARM = WORK / "go-warm"      # the Go cache with only the standard library
GO_CACHE = WORK / "go-cache"    # a copy of it, made new for each build
BLOOD_WARM = WORK / "blood-warm"      # the same for Blood
BLOOD_CACHE = WORK / "blood-cache"

JOYC = JOY / "build" / "release" / "joy" / "joyc.exe"
TCC = TOOLS / "tcc" / "tcc" / "tcc.exe"
VOX = TOOLS / "vox" / "vox.exe"
ONYX = TOOLS / "onyx" / "dist" / "onyx.exe"
C3C = TOOLS / "c3" / "c3" / "c3c.exe"
GO = TOOLS / "go" / "go" / "bin" / "go.exe"
DMD = TOOLS / "dmd" / "dmd2" / "windows" / "bin64" / "dmd.exe"
ODIN = TOOLS / "odin" / "dist" / "odin.exe"
BLC = TOOLS / "bl" / "bin" / "blc.exe"
ZIG = TOOLS / "zig" / "zig-x86_64-windows-0.17.1" / "zig.exe"
CAPY = TOOLS / "capy" / "target" / "release" / "capy.exe"
BLOOD = TOOLS / "blood" / "dist" / "bin" / "blood.exe"      # it needs clang and lld-link of LLVM, and link.exe's libraries


def rows():
    """One row per compiler. Each build runs in its own work folder and writes <program>.exe there.

    cmd: the build command. ext: the source file. install: what a user has to download and unpack.
    version: how to ask for the version. out: the output, if it is not <program>.exe.
    check: the build whose output is run, if it is not cmd. The sums of big100k wrap, and a debug build of Joy stops there.
    """
    def src(p, ext):
        if (p, ext) == ("hello", "joy"):
            return str(JOY / "tests" / "bench" / "hello.joy")
        return str(SRC / p / f"{p}.{ext}")
    return {
        "Joy": {"cmd": lambda p: [JOYC, "build", "-o", f"{p}.exe", src(p, "joy")], "ext": "joy",
                "check": lambda p: [JOYC, "build", "--no-check", "overflow", "-o", f"{p}.exe", src(p, "joy")],
                "install": [JOYC.parent], "version": None},
        "tcc": {"cmd": lambda p: [TCC, "-g", src(p, "c"), "-o", f"{p}.exe"], "ext": "c",
                "install": [TCC.parent], "version": [TCC, "-v"]},
        "Vox": {"cmd": lambda p: [VOX, src(p, "vx"), "--no-dce", "--no-inline", "--of", f"{p}.exe"], "ext": "vx",
                "install": [VOX], "version": None},
        "Onyx": {"cmd": lambda p: [ONYX, "build", "--debug", "-o", f"{p}.wasm", src(p, "onyx")], "ext": "onyx",
                 "install": [ONYX.parent], "version": [ONYX, "version"], "out": lambda p: f"{p}.wasm",
                 "run": lambda p: [ONYX, "run", f"{p}.wasm"]},
        "C3": {"cmd": lambda p: [C3C, "compile", src(p, "c3"), "-O0", "-g", "-o", p], "ext": "c3",
               "install": [C3C.parent], "version": [C3C, "--version"]},
        "Go": {"cmd": lambda p: [GO, "build", "-gcflags=all=-N -l", "-o", f"{p}.exe", src(p, "go")], "ext": "go",
               "install": [GO.parents[1]], "version": [GO, "version"]},
        "D": {"cmd": lambda p: [DMD, "-g", src(p, "d"), f"-of{p}.exe"], "ext": "d",
              "install": [DMD.parents[2]], "version": [DMD, "--version"]},
        "Odin": {"cmd": lambda p: [ODIN, "build", src(p, "odin"), "-file", "-debug", "-o:none", f"-out:{p}.exe"],
                 "ext": "odin", "install": [ODIN.parent], "version": [ODIN, "version"]},
        # BL writes next to its source, so it builds a copy in the work folder.
        "BL": {"cmd": lambda p: [BLC, f"{p}.bl", f"--output={p}", "--no-color"], "ext": "bl", "copy": True,
               "install": [BLC.parents[1]], "version": [BLC, "--version"]},
        "Zig": {"cmd": lambda p: [ZIG, "build-exe", src(p, "zig"), "--cache-dir", "zig-cache", "--global-cache-dir",
                                  WORK / "zig-global-cache", f"-femit-bin={p}.exe"], "ext": "zig",
                "install": [ZIG.parent], "version": [ZIG, "version"]},
        # Blood builds a package, so its source is in the work folder with a package.blood (prepare).
        "Blood": {"cmd": lambda p: [BLOOD, "build", "--dev", f"{p}.main", "-o", f"{p}.exe"], "ext": "blood", "copy": True,
                  "install": [BLOOD.parents[1]], "version": [BLOOD, "--version"]},
        # Capy wants its source below the folder it runs in, and writes to out/ there.
        "Capy": {"cmd": lambda p: [CAPY, "build", f"{p}.capy", "--mod-dir", (TOOLS / "capy" / "src").as_posix(), "-o", p],
                 "ext": "capy", "copy": True, "install": [CAPY, TOOLS / "capy" / "src" / "core", ZIG.parent],
                 "version": [CAPY, "--version"], "out": lambda p: f"out/{p}.exe"},
    }


def environment():
    e = dict(os.environ)
    tmp = WORK / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    e["TEMP"] = e["TMP"] = str(tmp)
    e["ONYX_PATH"] = str(ONYX.parent)
    e["GOCACHE"], e["GOPATH"] = str(GO_CACHE), str(WORK / "go-path")
    e["GOENV"], e["GOTOOLCHAIN"], e["GOFLAGS"] = "off", "local", ""
    e["APPDATA"] = str(WORK / "appdata")      # Go writes its telemetry folder there
    e["LOCALAPPDATA"] = str(WORK / "appdata")
    e["BLOOD_CACHE_DIR"], e["BLOOD_OBJ_CACHE"] = str(BLOOD_CACHE), str(BLOOD_CACHE / "objects")
    e["PATH"] = str(ZIG.parent) + os.pathsep + e["PATH"]    # Capy links with zig
    e["ZIG_GLOBAL_CACHE_DIR"], e["ZIG_LOCAL_CACHE_DIR"] = str(WORK / "zig-global-cache"), "zig-cache"
    return e


# ---------- one build in a job object ----------

class BasicLimit(ctypes.Structure):
    _fields_ = [("process_time", ctypes.c_int64), ("job_time", ctypes.c_int64), ("flags", wt.DWORD),
                ("min_set", ctypes.c_size_t), ("max_set", ctypes.c_size_t), ("processes", wt.DWORD),
                ("affinity", ctypes.c_size_t), ("priority", wt.DWORD), ("scheduling", wt.DWORD)]


class ExtendedLimit(ctypes.Structure):
    _fields_ = [("basic", BasicLimit), ("io", ctypes.c_ulonglong * 6), ("process_limit", ctypes.c_size_t),
                ("job_limit", ctypes.c_size_t), ("peak_process", ctypes.c_size_t), ("peak_job", ctypes.c_size_t)]


k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateJobObjectW.restype = wt.HANDLE
k32.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]
k32.QueryInformationJobObject.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD, ctypes.c_void_p]
k32.CloseHandle.argtypes = [wt.HANDLE]
ntdll = ctypes.WinDLL("ntdll")
ntdll.NtResumeProcess.argtypes = [wt.HANDLE]
CREATE_SUSPENDED = 0x4
EXTENDED_LIMIT_INFORMATION = 9


def measure(args, cwd, env):
    """Seconds and peak job commit in MB of one command."""
    job = k32.CreateJobObjectW(None, None)
    start = time.perf_counter()
    p = subprocess.Popen([str(a) for a in args], cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         creationflags=CREATE_SUSPENDED)
    if not k32.AssignProcessToJobObject(job, int(p._handle)):
        raise OSError(ctypes.get_last_error(), "AssignProcessToJobObject failed")
    ntdll.NtResumeProcess(int(p._handle))
    text, _ = p.communicate()
    seconds = time.perf_counter() - start
    limits = ExtendedLimit()
    k32.QueryInformationJobObject(job, EXTENDED_LIMIT_INFORMATION, ctypes.byref(limits), ctypes.sizeof(limits), None)
    k32.CloseHandle(job)
    if p.returncode != 0:
        raise SystemExit(f"{args}: exit {p.returncode}\n{text.decode('utf-8', 'replace')[-800:]}")
    return seconds, limits.peak_job / 2**20


# ---------- rows ----------

def prepare(name, row, prog):
    """An empty work folder with the files that must be there before the build."""
    d = WORK / "out" / name / prog
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    if row.get("copy"):
        for f in (SRC / prog).glob(f"{prog}*.{row['ext']}"):
            shutil.copy2(f, d / f.name)
    if name == "Blood":
        blood_package(d, prog)
        warm_copy(BLOOD_WARM, BLOOD_CACHE)
    if name == "Go":
        warm_copy(GO_WARM, GO_CACHE)
    return d


def warm_copy(warm, cache):
    """The cache as it is without anything of the program."""
    if cache.exists():
        shutil.rmtree(cache)
    if warm.exists():
        shutil.copytree(warm, cache)


def blood_package(d, prog):
    (d / "package.blood").write_text(f'Package {{ name: "{prog}", src: ".", entry: "{prog}.main" }}\n', newline="\n")


def warm_blood(env):
    """Fill the warm cache of Blood: build a program that only prints, then keep that cache."""
    if BLOOD_WARM.exists():
        return
    d = WORK / "blood-prime"
    d.mkdir(parents=True, exist_ok=True)
    (d / "prime.blood").write_text(gen_rivals.HELLO_BLOOD.replace("namespace hello", "namespace prime"), newline="\n")
    blood_package(d, "prime")
    subprocess.run([str(BLOOD), "build", "--dev", "prime.main", "-o", "prime.exe"], cwd=d, env=env, check=True)
    shutil.copytree(BLOOD_CACHE, BLOOD_WARM)


def warm_go(env):
    """Fill the warm Go cache: build a program that imports only fmt, then keep that cache."""
    if GO_WARM.exists():
        return
    d = WORK / "go-prime"
    d.mkdir(parents=True, exist_ok=True)
    (d / "prime.go").write_text('package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Println("prime")\n}\n')
    subprocess.run([str(GO), "build", "-gcflags=all=-N -l", "-o", "prime.exe", "prime.go"], cwd=d, env=env, check=True)
    shutil.copytree(GO_CACHE, GO_WARM)


def out_file(row, prog):
    return row["out"](prog) if "out" in row else f"{prog}.exe"


def check_output(name, row, prog, d, env):
    want = "hello, world"
    if prog != "hello":
        want = json.loads((SRC / prog / "expected.json").read_text(encoding="utf-8"))["checksum"]
    cmd = [str(a) for a in row["run"](prog)] if "run" in row else [str(d / out_file(row, prog))]
    p = subprocess.run(cmd, cwd=d, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
    got = p.stdout.decode("utf-8", "replace").strip().lower().rstrip("!")
    if got != str(want):
        raise SystemExit(f"{name} {prog}: printed {got[:80]!r}, not {want!r}")


def bytes_of(paths):
    return sum(f.stat().st_size for p in paths for f in ([p] if p.is_file() else p.rglob("*")) if f.is_file())


def row_facts(name, row, env):
    version = ""
    if row["version"]:
        v = subprocess.run([str(a) for a in row["version"]], capture_output=True, env=env)
        version = (v.stdout + v.stderr).decode("utf-8", "replace").strip().splitlines()[0]
        version = " ".join(version.replace(str(row["version"][0]), "").split())    # Odin prints its path
    exe = row["cmd"]("hello")[0]
    lines = sum(f.read_bytes().count(b"\n") for f in (SRC / "big100k").glob(f"big100k*.{row['ext']}"))
    return {"version": version, "sha256": hashlib.sha256(exe.read_bytes()).hexdigest(), "lines": lines,
            "install_mb": round(bytes_of(row["install"]) / 2**20, 1),
            "command": " ".join(pathlib.Path(a).name if os.sep in str(a) else str(a) for a in row["cmd"]("big100k"))}


def machine():
    ps = ("$c=Get-CimInstance Win32_Processor; $o=Get-CimInstance Win32_OperatingSystem; "
          "[pscustomobject]@{cpu=$c.Name.Trim(); ram_gb=[math]::Round($o.TotalVisibleMemorySize/1MB); os=$o.Caption; "
          "build=$o.BuildNumber; defender=(Get-MpComputerStatus).RealTimeProtectionEnabled} | ConvertTo-Json")
    return json.loads(subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True).stdout)


def measure_row(name, row, prog, env):
    """All builds of one row in one session."""
    first, _ = measure(row["cmd"](prog), prepare(name, row, prog), env)
    d = WORK / "out" / name / prog
    size = (d / out_file(row, prog)).stat().st_size
    if "check" in row:
        measure(row["check"](prog), d, env)
    check_output(name, row, prog, d, env)
    extra, count = (0, 5) if first > 1 else (2, 10)
    for _ in range(extra):
        measure(row["cmd"](prog), prepare(name, row, prog), env)
    runs = [measure(row["cmd"](prog), prepare(name, row, prog), env) for _ in range(count)]
    return {"seconds": [round(r[0], 4) for r in runs], "memory_mb": [round(r[1], 1) for r in runs], "bytes": size}


def tables(raw):
    """The results as Markdown tables, fastest build first."""
    def median(name, prog, key):
        return statistics.median(x for s in raw["sessions"] for x in s[f"{name}/{prog}"][key])
    names = sorted(raw["rows"], key=lambda n: median(n, "big100k", "seconds"))
    out = ["| Compiler | Build time | Memory | Lines |", "|---|---:|---:|---:|"]
    for n in names:
        out.append(f"| {n} | {median(n, 'big100k', 'seconds'):.3f} s | {median(n, 'big100k', 'memory_mb'):,.1f} MB | "
                   f"{raw['rows'][n]['lines']:,} |")
    out += ["", "| Compiler | Build time | Size of the program | Size of the compiler |", "|---|---:|---:|---:|"]
    for n in names:
        out.append(f"| {n} | {median(n, 'hello', 'seconds'):.3f} s | {raw['sessions'][0][n + '/hello']['bytes']:,} bytes | "
                   f"{raw['rows'][n]['install_mb']:,.1f} MB |")
    out += ["", "| Compiler | Version | Command | SHA-256 of the compiler |", "|---|---|---|---|"]
    for n in names:
        r = raw["rows"][n]
        out.append(f"| {n} | {r['version']} | `{r['command']}` | `{r['sha256']}` |")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sessions", type=int, default=3)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    only = [n.lower() for n in a.only.split(",") if n]
    picked = {n: r for n, r in rows().items() if (n.lower() in only if only else n != "Capy")}
    RESULTS.mkdir(parents=True, exist_ok=True)
    env = environment()
    gen_rivals.write_all()
    if "Go" in picked:
        warm_go(env)
    if "Blood" in picked:
        warm_blood(env)
    raw = {"date": time.strftime("%Y-%m-%d"), "machine": machine(), "sessions": [],
           "rows": {n: row_facts(n, r, env) for n, r in picked.items()}}
    order = [(n, p) for n in picked for p in ("big100k", "hello")]
    for s in range(a.sessions):
        turn = s * len(order) // 3
        session = {}
        for n, p in order[turn:] + order[:turn]:
            session[f"{n}/{p}"] = r = measure_row(n, picked[n], p, env)
            print(f"session {s + 1} {n:5} {p:8} {statistics.median(r['seconds']):7.3f} s  "
                  f"{statistics.median(r['memory_mb']):8.1f} MB  {r['bytes']:,} bytes", flush=True)
        raw["sessions"].append(session)
        (RESULTS / "raw.json").write_text(json.dumps(raw, indent=1), encoding="utf-8")
    (RESULTS / "tables.md").write_text(tables(raw), encoding="utf-8", newline="\n")
    print(tables(raw))


if __name__ == "__main__":
    main()
