from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def solve(text):
    grid = text.splitlines()
    h = len(grid)
    w = len(grid[0]) if h else 0
    for row in grid:
        if len(row) != w:
            raise ValueError("grid is not rectangular")

    numbers = []
    for r in range(h):
        c = 0
        while c < w:
            if grid[r][c].isdigit():
                start = c
                while c < w and grid[r][c].isdigit():
                    c += 1
                value = int(grid[r][start:c])
                cells = [(r, col) for col in range(start, c)]
                numbers.append((value, cells))
            else:
                c += 1

    part1 = 0
    gear_numbers = {}
    for idx, (value, cells) in enumerate(numbers):
        is_part = False
        for r, c in cells:
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0:
                        continue
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < h and 0 <= nc < w:
                        ch = grid[nr][nc]
                        if not ch.isdigit() and ch != ".":
                            is_part = True
                            if ch == "*":
                                gear_numbers.setdefault((nr, nc), set()).add(idx)
        if is_part:
            part1 += value

    part2 = 0
    for ids in gear_numbers.values():
        if len(ids) == 2:
            a, b = tuple(ids)
            part2 += numbers[a][0] * numbers[b][0]
    return part1, part2


def main():
    example = (HERE / "example.txt").read_text(encoding="ascii")
    assert solve(example) == (588, 14524)

    data = (HERE / "input.txt").read_text(encoding="ascii")
    a1, a2 = solve(data)
    out = f"day 03 part 1: {a1}\nday 03 part 2: {a2}\n"
    sys.stdout.buffer.write(out.encode("ascii"))


if __name__ == "__main__":
    main()
