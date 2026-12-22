def solve(data):
    first, _, text = data.partition(b"\n")
    k = int(first) % 26
    out = bytearray()
    for b in text:
        if 65 <= b <= 90:
            b = 65 + (b - 65 + k) % 26
        elif 97 <= b <= 122:
            b = 97 + (b - 97 + k) % 26
        out.append(b)
    return bytes(out), 0

TESTS = [
    b"3\nHello, World! xyz\n",
    b"-1\nabc ABC\n",
    b"0\nunchanged\n",
    b"-1000\nThe Quick Brown Fox\nJumps over 13 lazy dogs.\n",
    b"1000\n" + b"Zebra-zone " * 500,
]
