import sys
from pathlib import Path


def hash_str(s):
    v = 0
    for ch in s:
        v = ((v + ord(ch)) * 17) % 256
    return v


def parse_steps(text):
    raw = text.replace("\n", "").replace("\r", "")
    return [s for s in raw.split(",") if s != ""]


def part1(steps):
    return sum(hash_str(step) for step in steps)


def part2(steps):
    boxes = [[] for _ in range(256)]
    for step in steps:
        if step.endswith("-"):
            label = step[:-1]
            box = boxes[hash_str(label)]
            for i, (lab, _) in enumerate(box):
                if lab == label:
                    del box[i]
                    break
        else:
            label = step[:-2]
            op = step[-2]
            assert op == "="
            focal = int(step[-1])
            box = boxes[hash_str(label)]
            for i, (lab, _) in enumerate(box):
                if lab == label:
                    box[i] = (label, focal)
                    break
            else:
                box.append((label, focal))
    total = 0
    for bi, box in enumerate(boxes):
        for si, (_, focal) in enumerate(box, start=1):
            total += (bi + 1) * si * focal
    return total


base = Path(__file__).resolve().parent
ex = parse_steps((base / "example.txt").read_text())
assert part1(ex) == 2394
assert part2(ex) == 4874
inp = parse_steps((base / "input.txt").read_text())
a = part1(inp)
b = part2(inp)
sys.stdout.buffer.write(f"day 15 part 1: {a}\nday 15 part 2: {b}\n".encode())
