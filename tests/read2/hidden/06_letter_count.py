def solve(data):
    counts = {}
    for b in data.lower():
        if 97 <= b <= 122:
            counts[chr(b)] = counts.get(chr(b), 0) + 1
    items = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return "".join(f"{k}: {v}\n" for k, v in items).encode(), 0

TESTS = [
    b"Banana bread!\n",
    b"1234 !?\n",
    b"",
    b"The quick brown fox jumps over the lazy dog. THE QUICK BROWN FOX.\n",
    b"zzzZZyyYxX" * 1000,
]
