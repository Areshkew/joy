import re

def solve(data):
    words = len(re.findall(rb"[^ \t\n\r]+", data))
    return b"%d %d %d\n" % (data.count(b"\n"), words, len(data)), 0

TESTS = [
    b"one two  three\nfour\n",
    b"",
    b"   \t \r\n",
    b"no newline",
    bytes(range(256)) * 40,
]
