import re

def solve(data):
    lines = data.split(b"\n")
    mode, text = lines[0], lines[1]
    if mode == b"encode":
        out = b"".join(b"%d%s" % (len(m.group(0)), m.group(0)[:1]) for m in re.finditer(rb"(.)\1*", text, re.S))
    else:
        out = b"".join(m.group(2) * int(m.group(1)) for m in re.finditer(rb"([0-9]+)(.)", text, re.S))
    return out + b"\n", 0

TESTS = [
    b"encode\nWWWWBBBW  !\n",
    b"decode\n4W3B1W2 1!\n",
    b"encode\n\n",
    b"decode\n12x1y100z\n",
    b"encode\n" + b"a" * 1234 + b"b" + b"~" * 99 + b"cdeef" * 300 + b"\n",
]
