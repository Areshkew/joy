import random

def solve(data):
    nums = sorted(int(x) for x in data.split())
    m = nums[(len(nums) + 1) // 2 - 1]
    text = " ".join(map(str, nums)) + f"\nmin {nums[0]}\nmax {nums[-1]}\nmedian {m}\n"
    return text.encode(), 0

r = random.Random(12)
TESTS = [
    b"5\n-2\n9\n5\n",
    b"7\n",
    b"3\n1\n2\n",
    b"".join(b"%d\n" % r.randint(-9 * 10**18, 9 * 10**18) for _ in range(1000)),
    b"".join(b"%d\n" % r.randint(-50, 50) for _ in range(100000)),
]
