"""The model of tests/kit/regex.joy: random patterns of the syntax it
reads (see its header) and random texts, and what Python's re gives for
them. tests/regex/check_regex.joy runs the same cases through the kit and
compares.

Usage: py tests/regex/regex_model.py cases|expected
Each case is one line, "<flags> <pattern hex> <text hex>"; each expected
line gives search, match, fullmatch, finditer, sub and split results.
"""
import random
import re
import sys

FLAGS = [(1, re.M), (2, re.S), (4, re.I)]
COUNT = 3000


def char_atom(r):
    k = r.randrange(12)
    if k < 5:
        return r.choice(["a", "b", "c", "_", "-", " ", "\\n", "1", "A", "B", "\\.", "\\-", "\\(", "\\\\", "{"])
    if k < 7:
        return r.choice(["\\d", "\\D", "\\w", "\\W", "\\s", "\\S", "."])
    if k < 11:
        neg = "^" if r.randrange(3) == 0 else ""
        items = [r.choice(["a", "b", "c", "a-c", "A-C", "0-9", "_", "\\-", "\\d", "\\s", "\\w", " ", "\\n", "\\]"])
                 for _ in range(r.randrange(1, 4))]
        return "[" + neg + "".join(items) + "]"
    return r.choice(["a", "b"])


def quantified(r, atom):
    k = r.randrange(10)
    if k < 6:
        return atom
    q = r.choice(["*", "+", "?", "{2}", "{1,2}", "{0,3}", "{2,}"])
    if r.randrange(3) == 0:
        q += "?"
    return atom + q


def solid(r, depth):
    """A sequence that always takes at least one byte."""
    parts = [quantified(r, char_atom(r)) for _ in range(r.randrange(0, 3))]
    parts.insert(r.randrange(len(parts) + 1), char_atom(r))
    if depth > 0 and r.randrange(3) == 0:
        return solid(r, depth - 1) + "|" + solid(r, depth - 1)
    return "".join(parts)


def item(r, depth):
    k = r.randrange(20)
    if k < 12:
        return quantified(r, char_atom(r))
    if k < 14:
        return r.choice(["^", "$", "\\b", "\\B", "\\A", "\\Z"])
    if k < 18 and depth > 0:
        kind = r.choice(["(", "(", "(?:"])
        return quantified(r, kind + solid(r, depth - 1) + ")")
    if depth > 0:
        kind = r.choice(["(?=", "(?!"])
        return kind + sequence(r, depth - 1) + ")"
    return char_atom(r)


def sequence(r, depth):
    return "".join(item(r, depth) for _ in range(r.randrange(1, 5)))


def pattern(r):
    p = sequence(r, 2)
    if r.randrange(4) == 0:
        p += "|" + sequence(r, 1)
    return p


def cases():
    r = random.Random(2609)
    out = []
    while len(out) < COUNT:
        p = pattern(r)
        flags = 0
        for bit, _ in FLAGS:
            if r.randrange(4) == 0:
                flags |= bit
        try:
            c = re.compile(p, sum(f for bit, f in FLAGS if flags & bit))
        except re.error:
            continue
        if c.groups > 9:
            continue
        text = "".join(r.choice("abcAB_- 1\n.") for _ in range(r.randrange(0, 14)))
        out.append((flags, p, text, c))
    return out


def spans(m, groups):
    if m is None:
        return "-"
    return ",".join("%d:%d" % m.span(i) for i in range(groups + 1))


def expected_line(p, text, c):
    groups = c.groups
    parts = [spans(c.search(text), groups), spans(c.match(text), groups), spans(c.fullmatch(text), groups)]
    parts.append(";".join("%d:%d" % m.span() for m in c.finditer(text)))
    repl = "<\\1>" if groups >= 1 else "<>"
    parts.append(c.sub(repl, text).encode().hex())
    if groups == 0:
        parts.append(";".join(s.encode().hex() for s in c.split(text)))
    else:
        parts.append("-")
    return " ".join(parts)


def main():
    what = sys.argv[1]
    lines = []
    for flags, p, text, c in cases():
        if what == "cases":
            lines.append("%d %s %s" % (flags, p.encode().hex() or "-", text.encode().hex() or "-"))
        else:
            lines.append(expected_line(p, text, c))
    sys.stdout.buffer.write("".join(line + "\n" for line in lines).encode())


if __name__ == "__main__":
    main()
