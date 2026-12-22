import random
import re

def solve(data):
    counts = {}
    for w in re.findall(rb"[A-Za-z]+", data):
        w = w.lower()
        counts[w] = counts.get(w, 0) + 1
    items = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
    return b"".join(b"%s %d\n" % kv for kv in items), 0

r = random.Random(13)
VOCAB = ["a", "ab", "b", "joy", "Joy", "JOY", "lang", "x", "zeta", "alpha", "beta", "gamma", "delta", "omega", "pi"]
TESTS = [
    b"The cat and the hat. THE END, and the cat!\n",
    b"",
    b"123 456 !!!\n",
    b"one two three\n",
    " ".join(r.choice(VOCAB) + r.choice(["", ",", ".", "1", "--"]) for _ in range(20000)).encode() + b"\n",
]
