def solve(data):
    if not data:
        return b"", 0
    lines = data.split(b"\n")
    if data.endswith(b"\n"):
        lines.pop()
    return b"".join(l[::-1] + b"\n" for l in lines), 0

TESTS = [
    b"hello\nab c\n\nxyz",
    b"",
    b"single\n",
    b"\n\n\n",
    b"a man, a plan, a canal: panama\n" * 200 + b"no newline at end",
]
