"""Run the Joy-0 test suite (docs/language/joy0.md, section 10) against a command.

Usage:
    py tests/run_joy0_tests.py --interp "py bootstrap/joy0i/joy0i.py"
    py tests/run_joy0_tests.py --tests tests/joy1 --interp "..."

--tests picks another folder in the same format, such as tests/joy1.
--joy1 skips the tests whose second line is "// Joy-0 only: <reason>":
compile errors in Joy-0 that are valid Joy-1 (BOOT-7).

The runner appends the absolute path of each test file to the command. Each test
runs in its own folder under tests/work/. Relative paths in the command that exist
are made absolute first, so the command still works from that folder.
"""

import argparse
import concurrent.futures
import os
import re
import shlex
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEST_DIR = os.path.join(HERE, "joy0")
WORK_DIR = os.path.join(HERE, "work")
ERROR_LINE = re.compile(r":(\d+):(\d+): error:")


def split_command(text):
    windows = os.name == "nt"
    parts = shlex.split(text, posix=not windows)
    result = []
    for part in parts:
        if windows and len(part) >= 2 and part[0] == part[-1] == '"':
            part = part[1:-1]
        if not os.path.isabs(part) and os.path.exists(part):
            part = os.path.abspath(part)
        result.append(part)
    return result


def read_header(path):
    with open(path, "rb") as f:
        first = f.readline().decode("ascii", "replace").rstrip("\r\n")
    m = re.fullmatch(r"// (exit|error): (\d+)(?: E\d+)?", first)
    if not m:
        return None, None
    return m.group(1), int(m.group(2))


def first_line(data):
    text = data.decode("utf-8", "replace").strip()
    return text.splitlines()[0] if text else "(nothing)"


def describe_diff(got, want):
    i = 0
    while i < len(got) and i < len(want) and got[i] == want[i]:
        i += 1
    return "stdout differs at byte %d: got %r, want %r" % (i, got[i:i + 20], want[i:i + 20])


def joy0_only(path):
    with open(path, "rb") as f:
        f.readline()
        return f.readline().startswith(b"// Joy-0 only:")


def run_test(command, joy_path, timeout, work_dir):
    stem = os.path.splitext(os.path.basename(joy_path))[0]
    kind, value = read_header(joy_path)
    if kind is None:
        return False, "first line is not '// exit: N' or '// error: N'"

    def sibling(ext):
        path = os.path.splitext(joy_path)[0] + ext
        if os.path.exists(path):
            with open(path, "rb") as f:
                return f.read()
        return None

    stdin_bytes = sibling(".in") or b""
    want_out = sibling(".out") or b""

    work = os.path.join(work_dir, stem)
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)

    try:
        proc = subprocess.run(command + [joy_path], input=stdin_bytes, capture_output=True,
                              cwd=work, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, "timed out after %d s" % timeout
    except OSError as e:
        return False, "could not start the command: %s" % e

    code = proc.returncode
    if kind == "error":
        if code != 1:
            return False, "exit %d, want 1 (compile error); stderr: %s" % (code, first_line(proc.stderr))
        m = ERROR_LINE.search(proc.stderr.decode("utf-8", "replace"))
        if not m:
            return False, "no '<file>:<line>:<column>: error:' line in stderr: %s" % first_line(proc.stderr)
        if int(m.group(1)) != value:
            return False, "error on line %s, want line %d: %s" % (m.group(1), value,
                                                                  first_line(proc.stderr))
        return True, ""

    if os.name != "nt":
        value &= 0xFF       # Linux keeps the low 8 bits of an exit code
    if code != value:
        return False, "exit %d, want %d; stderr: %s" % (code, value, first_line(proc.stderr))
    if proc.stdout != want_out:
        return False, describe_diff(proc.stdout, want_out)
    return True, ""


def main():
    parser = argparse.ArgumentParser(description="Run the Joy-0 tests.")
    parser.add_argument("--interp", required=True,
                        help='command to run a test, e.g. "py bootstrap/joy0i/joy0i.py"')
    parser.add_argument("--timeout", type=int, default=60, help="seconds per test (default 60)")
    parser.add_argument("--jobs", type=int, default=os.cpu_count(),
                        help="tests run at the same time (default: number of processors)")
    parser.add_argument("--tests", default=TEST_DIR, help="the test folder (default tests/joy0)")
    parser.add_argument("--joy1", action="store_true", help="skip the tests marked '// Joy-0 only:'")
    args = parser.parse_args()

    command = split_command(args.interp)
    test_dir = os.path.abspath(args.tests)
    tests = sorted(f for f in os.listdir(test_dir) if f.endswith(".joy"))
    skipped = []
    if args.joy1:
        skipped = [f for f in tests if joy0_only(os.path.join(test_dir, f))]
        tests = [f for f in tests if f not in skipped]
    work_dir = os.path.join(WORK_DIR, os.path.basename(test_dir))
    os.makedirs(work_dir, exist_ok=True)

    # Each test has its own folder, so tests can run at the same time.
    # Results are printed in name order.
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = pool.map(lambda name: run_test(command, os.path.join(test_dir, name), args.timeout,
                                                 work_dir), tests)
    for name in skipped:
        print("SKIP %s (Joy-0 only)" % name)
    failed = []
    for name, (ok, reason) in zip(tests, results):
        if ok:
            print("PASS %s" % name)
        else:
            print("FAIL %s: %s" % (name, reason))
            failed.append(name)
        sys.stdout.flush()

    print("%d passed, %d failed, %d skipped, %d total" % (len(tests) - len(failed), len(failed),
                                                       len(skipped), len(tests) + len(skipped)))
    return 0 if not failed and tests else 1


if __name__ == "__main__":
    sys.exit(main())
