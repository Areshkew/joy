import random

def solve(data):
    nums = [int(x) for x in data.split()]
    n, m, p = nums[0:3]
    a = nums[3:3 + n * m]
    b = nums[3 + n * m:3 + n * m + m * p]
    out = []
    for i in range(n):
        out.append(" ".join(str(sum(a[i * m + k] * b[k * p + j] for k in range(m))) for j in range(p)))
    return ("\n".join(out) + "\n").encode(), 0

def matrices(r, n, m, p, lo, hi, gap=" "):
    lines = [f"{n} {m} {p}"]
    for _ in range(n):
        lines.append(gap.join(str(r.randint(lo, hi)) for _ in range(m)))
    for _ in range(m):
        lines.append(gap.join(str(r.randint(lo, hi)) for _ in range(p)))
    return ("\n".join(lines) + "\n").encode()

r = random.Random(9)
TESTS = [
    b"2 3 2\n1 2 3\n4 5 6\n7 8\n9 10\n11 12\n",
    b"1 1 1\n-7\n6\n",
    matrices(r, 3, 4, 5, -9, 9, "   "),
    matrices(r, 50, 50, 50, -1000, 1000),
    matrices(r, 1, 50, 1, -10**6, 10**6),
]
