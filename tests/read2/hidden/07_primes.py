def solve(data):
    n = int(data)
    sieve = bytearray([1]) * (n + 1)
    primes = []
    for i in range(2, n + 1):
        if sieve[i]:
            primes.append(i)
            for j in range(i * i, n + 1, i):
                sieve[j] = 0
    return "".join(f"{p}\n" for p in primes).encode() + f"count: {len(primes)}\n".encode(), 0

TESTS = [b"10\n", b"0\n", b"1\n", b"2\n", b"200000\n"]
