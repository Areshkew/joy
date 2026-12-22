def solve(data):
    n = int(data)
    out = []
    for i in range(1, n + 1):
        out.append("FizzBuzz" if i % 15 == 0 else "Fizz" if i % 3 == 0 else "Buzz" if i % 5 == 0 else str(i))
    return ("\n".join(out) + "\n").encode(), 0

TESTS = [b"5\n", b"1\n", b"15\n", b"100\n", b"1000\n"]
