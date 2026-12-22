import os
import sys

CATS = "xmas"


def parse(lines):
    blank = lines.index("")
    wf_lines = lines[:blank]
    part_lines = lines[blank + 1:]
    workflows = {}
    for line in wf_lines:
        name, rest = line.split("{", 1)
        assert rest.endswith("}")
        rules = []
        for tok in rest[:-1].split(","):
            if ":" in tok:
                cond, dest = tok.split(":")
                cat = cond[0]
                op = cond[1]
                num = int(cond[2:])
                rules.append((cat, op, num, dest))
            else:
                rules.append((None, None, None, tok))
        workflows[name] = rules
    parts = []
    for line in part_lines:
        body = line.strip()[1:-1]
        vals = {}
        for item in body.split(","):
            k, v = item.split("=")
            vals[k] = int(v)
        parts.append((vals["x"], vals["m"], vals["a"], vals["s"]))
    return workflows, parts


def accepted(workflows, vals):
    x, m, a, s = vals
    cur = {"x": x, "m": m, "a": a, "s": s}
    wf = "in"
    while True:
        if wf == "A":
            return True
        if wf == "R":
            return False
        for cat, op, num, dest in workflows[wf]:
            if cat is None:
                wf = dest
                break
            v = cur[cat]
            if (op == "<" and v < num) or (op == ">" and v > num):
                wf = dest
                break


def solve_part1(workflows, parts):
    total = 0
    for vals in parts:
        if accepted(workflows, vals):
            total += sum(vals)
    return total


def solve_part2(workflows, upper=4000):
    memo = {}

    def count_dest(wf, ranges):
        if wf == "A":
            prod = 1
            for lo, hi in ranges:
                prod *= max(0, hi - lo + 1)
            return prod
        if wf == "R":
            return 0
        return count_rules(wf, 0, ranges)

    def count_rules(wf, idx, ranges):
        key = (wf, idx, ranges)
        if key in memo:
            return memo[key]
        rules = workflows[wf]
        cat, op, num, dest = rules[idx]
        if cat is None:
            res = count_dest(dest, ranges)
        else:
            ci = CATS.index(cat)
            lo, hi = ranges[ci]
            if op == "<":
                t_lo, t_hi = lo, min(hi, num - 1)
                f_lo, f_hi = max(lo, num), hi
            else:
                t_lo, t_hi = max(lo, num + 1), hi
                f_lo, f_hi = lo, min(hi, num)
            res = 0
            if t_lo <= t_hi:
                nr = list(ranges)
                nr[ci] = (t_lo, t_hi)
                res += count_dest(dest, tuple(nr))
            if f_lo <= f_hi:
                nr = list(ranges)
                nr[ci] = (f_lo, f_hi)
                res += count_rules(wf, idx + 1, tuple(nr))
        memo[key] = res
        return res

    return count_dest("in", tuple((1, upper) for _ in range(4)))


def read_lines(path):
    with open(path, "r", encoding="utf-8") as f:
        return [line.rstrip("\n") for line in f]


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ex_wf, ex_parts = parse(read_lines(os.path.join(here, "example.txt")))
    assert solve_part1(ex_wf, ex_parts) == 14082
    assert solve_part2(ex_wf) == 162444876000000
    wf, parts = parse(read_lines(os.path.join(here, "input.txt")))
    a1 = solve_part1(wf, parts)
    a2 = solve_part2(wf)
    sys.stdout.buffer.write(f"day 19 part 1: {a1}\nday 19 part 2: {a2}\n".encode())


if __name__ == "__main__":
    main()