"""Python's zlib unpacks what tests/std/packs.joy packed with std/compress.

Usage: py tests/std/packs.py <the words of the command that runs packs.joy>
"""
import os
import random
import struct
import subprocess
import sys
import tempfile
import zlib


def item(r, k):
    n = r.choice([0, 1, 2, 3, 4, 7, 8, 9, 258, 259, r.randrange(3000), r.randrange(200000)])
    if k % 5 == 0:
        return r.randbytes(n)
    if k % 5 == 1:
        return bytes([r.randrange(256)]) * n
    if k % 5 == 2:                      # words
        words = [r.randbytes(r.randrange(1, 9)).hex().encode() for _ in range(50)]
        return b" ".join(r.choice(words) for _ in range(n // 9))
    if k % 5 == 3:                      # some bytes far more often than others: long codes
        data = []
        a, b = 1, 1
        while len(data) + a < n:
            data += [len(data) % 251] * a
            a, b = b, a + b
        r.shuffle(data)
        return bytes(data)
    data = bytearray(r.randbytes(50))   # pieces that come again, from near and far
    while len(data) < n:
        at = max(0, len(data) - r.choice([1, 3, 300, 32767, 32768, 32769]))
        data += data[at:at + r.randrange(1, 400)]
    return bytes(data)


def main():
    r = random.Random(20)
    items = [item(r, k) for k in range(600)]
    with tempfile.TemporaryDirectory() as folder:
        with open(os.path.join(folder, "in"), "wb") as f:
            for data in items:
                f.write(struct.pack("<I", len(data)) + data)
        p = subprocess.run(sys.argv[1:] + ["in", "out"], cwd=folder, capture_output=True)
        if p.returncode != 0:
            sys.exit("exit code %d: %s" % (p.returncode, p.stderr[-600:]))
        with open(os.path.join(folder, "out"), "rb") as f:
            out = f.read()
    at = 0
    for k, data in enumerate(items):
        n, = struct.unpack_from("<I", out, at)
        d = zlib.decompressobj([-15, 15, 31][k % 3])
        back = d.decompress(out[at + 4:at + 4 + n])
        if back != data or not d.eof or d.unused_data:
            sys.exit("item %d of %d bytes at level %d is wrong" % (k, len(data), k % 10))
        at += 4 + n
    if at != len(out):
        sys.exit("bytes after the last item")


if __name__ == "__main__":
    main()
