# run_seed_lexer_tests.py: checks the seed lexer against the interpreter.
#
# Usage:
#     py tests/run_seed_lexer_tests.py [--seed build/joy0.exe]
#                                      [--interp "py bootstrap/joy0i/joy0i.py"]
#
# Milestone 1.2 (docs/plan/roadmap.md): for every file, "joy0 --tokens" must
# print the same token list as "joy0i.py --tokens". The script runs both on:
#   - every tests/joy0/*.joy file, one at a time;
#   - all of them in one command;
#   - the lexer cases below, written to tests/work/lexer/;
#   - a file that does not exist.
# It compares standard output byte for byte, the exit code, and standard
# error. Python writes "\r\n" line ends to standard error on Windows, so
# standard error is compared with "\r\n" changed to "\n".

import argparse
import concurrent.futures
import os
import pathlib
import shlex
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

# Lexer cases: name -> exact file bytes. Each covers one rule of
# docs/language/joy0.md sections 1 and 2, or one error and its position.
CASES = {
    "empty": b"",
    "no_final_line_end": b"x := 1",
    "only_comment": b"// hi",
    "comment_at_end": b"a //",
    "crlf": b"a\r\nb\r\n",
    "tabs": b"\tx\t:= 1;",
    "lines_and_columns": b"\n\n   x\n  y",
    "slash_not_comment": b"a / b /",
    "names": b"_ _a a1 A_b9 iff _if If",
    "keywords": b"if else while break continue return struct cast size_of true false null",
    "all_punct": b":: := -> == != <= >= << >> && || .* : ; , . ( ) { } [ ] = < > + - * / % & | ^ ~ !",
    "punct_longest": b"a:::=b..*c<<=d->-e!==f",
    "int_then_dot": b"1.5 0 0;",
    "u64_max": b"18446744073709551615",
    "u64_over": b"18446744073709551616",
    "u64_over_then_letter": b"99999999999999999999x",
    "hex": b"0x1F 0xabcdef 0xABCDEF",
    "hex_max": b"0xFFFFFFFFFFFFFFFF",
    "hex_over": b"0x10000000000000000",
    "hex_leading_zeros": b"0x000000000000000000001",
    "hex_no_digits": b"0x",
    "hex_no_digits_letter": b"0xg",
    "capital_x": b"0X1",
    "leading_zero": b"012",
    "leading_zero_then_letter": b"01a",
    "number_then_letter": b"12ab",
    "number_then_underscore": b"0_",
    "string_escapes": rb'x "\n\t\r\0\\\"\x41\xfF" y',
    "string_with_slashes": b'"// not a comment" x',
    "string_empty": b'""',
    "string_unknown_escape": rb'"\q"',
    "string_x_one_digit": rb'"\x4"',
    "string_x_bad_digit": rb'"\xg1"',
    "string_x_at_end": rb'"\x',
    "string_x_one_at_end": rb'"\x4',
    "string_backslash_at_end": b'"\\',
    "string_cr": b'x := "a\rb";\n',
    "string_not_closed_eof": b'x := "abc',
    "string_not_closed_line": b'x := "abc\ny',
    "directives": b"#foreign #library #char",
    "directive_unknown": b"x #foo",
    "directive_empty": b"# foreign",
    "directive_with_digit": b"#char2",
    "unexpected_at": b"a @ b",
    "unexpected_dollar": b"$",
    "unexpected_quote": b"'",
    "unexpected_backtick": b"`",
    "unexpected_question": b"?",
    "unexpected_backslash": b"\\",
    "bad_byte_after_code": b"x := 1;\n\x01",
    "bad_byte_in_comment": b"// \xff\n",
    "bad_byte_in_string": b'"a\x80"',
    "bad_byte_del": b"a\x7f",
    "bad_byte_after_name": b"ab\x00",
    "bad_byte_nul_middle": b"a\x00b",
    "bad_byte_late": b"a b c\n// fine\n\"s\" \x1b",
}


def run(command):
    result = subprocess.run(command, capture_output=True)
    return result.returncode, result.stdout, result.stderr.replace(b"\r\n", b"\n")


def compare(label, seed, interp, files, failures):
    a = run(seed + ["--tokens"] + files)
    b = run(interp + ["--tokens"] + files)
    if a == b:
        return True
    lines = [f"FAIL {label}"]
    for name, x, y in (("exit code", a[0], b[0]), ("stdout", a[1], b[1]), ("stderr", a[2], b[2])):
        if x != y:
            lines.append(f"  {name}: seed {x[:300]!r}")
            lines.append(f"  {name}: interp {y[:300]!r}")
    failures.append("\n".join(lines))
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", default=str(ROOT / "build" / "joy0.exe"))
    parser.add_argument("--interp", default="py bootstrap/joy0i/joy0i.py")
    args = parser.parse_args()
    seed = [args.seed]
    interp = shlex.split(args.interp, posix=False)

    work = ROOT / "tests" / "work" / "lexer"
    work.mkdir(parents=True, exist_ok=True)

    # Relative paths, so the file names in error messages are the same.
    test_files = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "tests" / "joy0").glob("*.joy"))
    case_files = []
    for name, data in CASES.items():
        path = work / f"{name}.joy"
        path.write_bytes(data)
        case_files.append(path.relative_to(ROOT).as_posix())

    os.chdir(ROOT)
    failures = []
    runs = [(f, [f]) for f in test_files + case_files]
    runs.append(("all tests/joy0 files at once", test_files))
    runs.append(("missing file", [test_files[0], "tests/work/lexer/no_such_file.joy"]))
    with concurrent.futures.ThreadPoolExecutor(max_workers=os.cpu_count()) as pool:
        results = list(pool.map(lambda run: compare(run[0], seed, interp, run[1], failures), runs))
    passed = sum(results)
    for failure in failures:
        print(failure)
    print(f"{passed} passed, {len(failures)} failed ({len(test_files)} test files, {len(case_files)} lexer cases, 2 more runs)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
