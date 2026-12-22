import os
import sys


def capacity(lines, part):
    x = y = 0
    perimeter = 0
    area2 = 0
    step = {"R": (1, 0), "L": (-1, 0), "D": (0, 1), "U": (0, -1)}
    for line in lines:
        d, dist_s, color_tok = line.split()
        if part == 1:
            dstate = d
            dist = int(dist_s)
        else:
            color = color_tok[2:-1]
            dist = int(color[:5], 16)
            dstate = "RDLU"[int(color[5], 16)]
        dx, dy = step[dstate]
        nx, ny = x + dx * dist, y + dy * dist
        area2 += x * ny - nx * y
        perimeter += dist
        x, y = nx, ny
    assert (x, y) == (0, 0)
    return (abs(area2) + perimeter) // 2 + 1


def read_lines(path):
    with open(path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ex = read_lines(os.path.join(here, "example.txt"))
    assert capacity(ex, 1) == 74
    assert capacity(ex, 2) == 443463776991
    lines = read_lines(os.path.join(here, "input.txt"))
    a1 = capacity(lines, 1)
    a2 = capacity(lines, 2)
    sys.stdout.buffer.write(f"day 18 part 1: {a1}\nday 18 part 2: {a2}\n".encode())


if __name__ == "__main__":
    main()