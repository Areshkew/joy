"""Compare an HTTP server in Joy, Go, Rust and Blood with the same client (Linux).

The servers do the same: they answer /plaintext with "Hello, World!", and /users/42/posts/100 with both numbers as JSON.

- joy: http/serve.joy, with std/http
- go: http/serve.go, with net/http
- rust: http/rust/, with hyper and tokio
- blood: the server that Blood made for its own numbers, benches/http/blood of
  https://github.com/anomalyco/blood-benchmarks (MIT licence), with its package http

The client is wrk. It keeps its connections open and asks again as soon as an answer is there. The server has the first
4 cores (8 threads) of the processor, and wrk the other 4. Everything is made for each x86-64 processor.

Each server first answers one request of each kind, which must be right. Then each round starts every server anew, in
another order, and measures each case for --seconds. An error or an answer that is not 200 stops the measurement. The
result is the median of all rounds. Memory is the most that the server used in a round.

The tools are those of compare_large.py, in ~/joy-tools/large, with blood-src/ (the source of Blood at the version of
blood/) and wrk/root/ (the unpacked packages wrk and libluajit-5.1-2 of Ubuntu 24.04). Work files:
~/joy-tools/large/http. Results: build/compare/http.json and http.md. compare_http.json, next to this script, is the
http.json of the numbers on site/comparison.md.

Run: python3 tests/bench/compare_http.py --joy <joy for Linux> [--rounds 5] [--seconds 3] [--only joy,go]
"""

import argparse
import concurrent.futures
import json
import os
import pathlib
import re
import shutil
import statistics
import subprocess
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tests" / "bench" / "http"
TOOLS = pathlib.Path.home() / "joy-tools" / "large"
WORK = TOOLS / "http"
RESULTS = ROOT / "build" / "compare"
LLVM = TOOLS / "llvm" / "usr" / "lib"
LLVM_LIBS = f"{LLVM / 'x86_64-linux-gnu'}:{LLVM / 'llvm-23' / 'lib'}"
WRK = TOOLS / "wrk" / "root" / "usr"

ARMS = ["joy", "go", "rust", "blood"]
PORT = 18080
ANSWERS = {"/plaintext": ("text/plain", b"Hello, World!"),
           "/users/42/posts/100": ("application/json", b'{"user":"42","post":"100"}')}
CASES = [("/plaintext", 64), ("/users/42/posts/100", 64), ("/plaintext", 512)]


def run(cmd, cwd, env):
    r = subprocess.run([str(x) for x in cmd], cwd=cwd, env=env, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"{cmd[0]}: exit {r.returncode}\n{(r.stdout + r.stderr)[-3000:]}")


def build(arm, joy):
    """Builds the server of one language. Returns its command."""
    folder = WORK / arm
    if folder.exists():
        shutil.rmtree(folder)
    out = folder / "serve"
    env = {"HOME": str(WORK / "home"), "LC_ALL": "C", "PATH": "/usr/bin:/bin"}
    (WORK / "home").mkdir(parents=True, exist_ok=True)
    if arm == "rust":
        shutil.copytree(SOURCE / "rust", folder)
        env.update(CARGO_HOME=str(WORK / "cargo"), RUSTFLAGS="-C target-cpu=x86-64")
        env["PATH"] = f"{TOOLS / 'rust' / 'bin'}:{env['PATH']}"
        run(["cargo", "build", "--release", "--locked"], folder, env)
        return [folder / "target" / "release" / "serve", PORT]
    if arm == "blood":
        source = TOOLS / "blood-src"
        shutil.copytree(source / "std", folder / "std")
        for p in ["http", "schedule", "tls", "verify"]:
            shutil.copytree(source / "pkg" / p, folder / "pkg" / p)
        shutil.copytree(TOOLS / "blood-benchmarks" / "benches" / "http" / "blood", folder / "httpbench")
        manifest = folder / "httpbench" / "package.blood"
        manifest.write_text(manifest.read_text().replace("caps: [.Net]", "caps: [.Net, .Clock, .Fs, .Process, .Random, .Scheduler]"))  # for 0.0.22
        (folder / "workspace.blood").write_text('Workspace {\n    members: ["std", "pkg/http", "pkg/schedule", "pkg/tls", "pkg/tls/io", "pkg/verify", "httpbench"]\n}\n')
        env.update(BLOOD_CACHE_DIR=str(WORK / "blood-cache"), BLOOD_OBJ_CACHE=str(WORK / "blood-objects"), BLOOD_CPU="x86-64", LD_LIBRARY_PATH=LLVM_LIBS)
        env["PATH"] = f"{TOOLS / 'blood'}:{LLVM / 'llvm-23' / 'bin'}:{env['PATH']}"
        run(["blood", "load", "."], folder, env)
        run(["blood", "build", "--release", "--lto=thin", "httpbench.main", "-o", out], folder, env)
        return [out, "serve", PORT, 8]
    folder.mkdir(parents=True)
    source = folder / f"serve.{arm}"
    shutil.copy(SOURCE / source.name, source)
    if arm == "joy":
        run([joy, "build", "--optimize", "-o", out, source], folder, env)
    else:
        env.update(GOCACHE=str(WORK / "go-cache"), GOPATH=str(WORK / "gopath"), GOTOOLCHAIN="local", GOTELEMETRY="off", GOAMD64="v1")
        run([TOOLS / "go" / "bin" / "go", "build", "-o", out, source], folder, env)
    return [out, PORT]


def ask(path):
    with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", timeout=5) as r:
        return r.headers["Content-Type"], r.read(), r.headers["Date"] is not None


def start(arm, command):
    """Starts a server on the first 4 cores and checks its answers."""
    server = subprocess.Popen(["taskset", "-c", "0-7"] + [str(x) for x in command], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for k in range(100):
        try:
            ask("/plaintext")
            break
        except OSError:
            time.sleep(0.05)
    for path, (kind, body) in ANSWERS.items():
        if ask(path) != (kind, body, True):
            server.kill()
            raise SystemExit(f"{arm}: wrong answer for {path}: {ask(path)}")
    return server


def measure(path, connections, seconds):
    """Requests in each second, and the time in microseconds in which 99 of 100 answers came."""
    for k in range(5):
        r = subprocess.run(["taskset", "-c", "8-15", str(WRK / "bin" / "wrk"), "-t8", f"-c{connections}", f"-d{seconds}s", "--latency",
                            f"http://127.0.0.1:{PORT}{path}"], capture_output=True, text=True, env={"LD_LIBRARY_PATH": str(WRK / "lib" / "x86_64-linux-gnu")})
        text = r.stdout
        # wrk has no other clock than that of WSL, which jumps now and then: such a run does not count.
        took = re.search(r"requests in ([\d.]+)s,", text)
        if took and abs(float(took[1]) - seconds) < 0.15:
            break
    if r.returncode != 0 or "Non-2xx" in text or "Socket errors" in text:
        raise SystemExit(f"wrk failed for {path}:\n{text}{r.stderr}")
    number, unit = re.search(r"99%\s+([\d.]+)(us|ms|s)", text).groups()
    return float(re.search(r"Requests/sec:\s+([\d.]+)", text)[1]), float(number) * {"us": 1, "ms": 1000, "s": 1000000}[unit]


def most_memory(server):
    text = pathlib.Path(f"/proc/{server.pid}/status").read_text()
    return int(re.search(r"VmHWM:\s+(\d+)", text)[1])


def table(raw):
    """The medians as a Markdown table."""
    def middle(a, case, k):
        return statistics.median(x[k] for x in raw["runs"][a][case])
    cases = [f"{p} {c}" for p, c in CASES]
    rows = ["| Server | " + " | ".join(cases) + " | " + " | ".join("99% " + c for c in cases) + " | Memory |", "|---|" + "---:|" * (2 * len(cases) + 1)]
    for a in raw["runs"]:
        rows.append(f"| {a} | " + " | ".join(f"{middle(a, c, 0):,.0f}" for c in cases) + " | " + " | ".join(f"{middle(a, c, 1) / 1000:.2f} ms" for c in cases)
                    + f" | {statistics.median(raw['memory_kb'][a]) / 1024:.0f} MB |")
    return "\n".join(rows) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--joy", required=True)
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--seconds", type=int, default=3)
    ap.add_argument("--only", default=",".join(ARMS))
    a = ap.parse_args()
    joy = str(pathlib.Path(a.joy).resolve())
    arms = [x for x in ARMS if x in a.only.split(",")]
    RESULTS.mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor() as pool:
        commands = dict(zip(arms, pool.map(lambda arm: build(arm, joy), arms)))
    raw = {"date": time.strftime("%Y-%m-%d"), "seconds": a.seconds, "runs": {arm: {f"{p} {c}": [] for p, c in CASES} for arm in arms},
           "memory_kb": {arm: [] for arm in arms}}
    for r in range(a.rounds):
        for arm in arms[r % len(arms):] + arms[:r % len(arms)]:
            server = start(arm, commands[arm])
            try:
                measure(*CASES[0], 1)
                for path, connections in CASES:
                    raw["runs"][arm][f"{path} {connections}"].append(measure(path, connections, a.seconds))
                raw["memory_kb"][arm].append(most_memory(server))
            finally:
                server.kill()
                server.wait()
    (RESULTS / "http.json").write_text(json.dumps(raw, indent=1), encoding="utf-8")
    (RESULTS / "http.md").write_text(table(raw), encoding="utf-8")
    print(table(raw))


if __name__ == "__main__":
    main()
