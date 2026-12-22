# Runs the joy0i smoke checks in this folder and prints PASS or FAIL for each.
# Each name.joy starts with "// exit: N" or "// error: LINE" (joy0.md section 10).
# name.out is the expected standard output, name.in the standard input.
# Usage: py run_smoke.py

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
JOY0I = os.path.join(HERE, "..", "joy0i.py")

# Program arguments for tests that need them.
PROGRAM_ARGS = {"io.joy": ["a", "b c"]}


# Runs joy0i with the given arguments and returns (exit code, stdout, stderr).
def run(args, stdin_bytes=b""):
    result = subprocess.run([sys.executable, JOY0I] + args, input=stdin_bytes,
                            capture_output=True, cwd=HERE)
    return result.returncode, result.stdout, result.stderr


# Checks one test program. Returns an error text, or None if it passes.
def check_program(name):
    path = os.path.join(HERE, name)
    with open(path, "rb") as file:
        first = file.readline().decode("ascii").strip()
    stem = path[:-4]
    stdin_bytes = b""
    if os.path.exists(stem + ".in"):
        with open(stem + ".in", "rb") as file:
            stdin_bytes = file.read()
    args = [name]
    if name in PROGRAM_ARGS:
        args += ["--"] + PROGRAM_ARGS[name]
    code, out, err = run(args, stdin_bytes)
    if first.startswith("// error:"):
        line = first.split(":")[1].strip()
        parts = err.decode("ascii", errors="replace").split(":")
        if code != 1 or len(parts) < 3 or parts[1] != line:
            return f"want error on line {line}, got exit {code}, stderr {err!r}"
        return None
    want_code = int(first.split(":")[1])
    want_out = b""
    if os.path.exists(stem + ".out"):
        with open(stem + ".out", "rb") as file:
            want_out = file.read()
    if code != want_code or out != want_out:
        return f"want exit {want_code} out {want_out!r}, got exit {code} out {out!r} stderr {err!r}"
    return None


# Checks the --tokens example of joy0.md section 2.
def check_tokens():
    sample = os.path.join(HERE, "tokens_sample.joy.txt")
    with open(sample, "wb") as file:
        file.write(b"x := 0x1F; // done")
    code, out, err = run(["--tokens", "tokens_sample.joy.txt"])
    want = b"1:1 NAME x\n1:3 PUNCT :=\n1:6 INT 0x1F\n1:10 PUNCT ;\n1:19 EOF\n"
    os.remove(sample)
    if code != 0 or out != want:
        return f"got exit {code} out {out!r} stderr {err!r}"
    return None


# Runs every check and returns the process exit code.
def main():
    failures = 0
    names = sorted(n for n in os.listdir(HERE) if n.endswith(".joy"))
    results = [(n, check_program(n)) for n in names]
    results.append(("--tokens example", check_tokens()))
    for name, problem in results:
        if problem is None:
            print(f"PASS {name}")
        else:
            failures += 1
            print(f"FAIL {name}: {problem}")
    tmp = os.path.join(HERE, "smoke_tmp.txt")
    if os.path.exists(tmp):
        os.remove(tmp)
    print(f"{len(results) - failures} passed, {failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
