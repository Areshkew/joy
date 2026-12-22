import random

def solve(data):
    return b"%d\n" % sum(int(x) for x in data.split()), 0

r = random.Random(2)
TESTS = [
    b"10\n-3\n25\n",
    b"",
    b"-5\n",
    b"9223372036854775807\n-1\n-9223372036854775806\n",
    b"".join(b"%d\n" % r.randint(-10**9, 10**9) for _ in range(5000)),
]
