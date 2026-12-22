import pathlib
import random

rng = random.Random(20231215)
labels = []
seen = set()
while len(labels) < 30:
    name = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz")
                    for _ in range(rng.randint(2, 5)))
    if name not in seen:
        seen.add(name)
        labels.append(name)

steps = []
present = set()
saw_replace = False
saw_remove_existing = False
saw_remove_missing = False
for _ in range(110):
    label = rng.choice(labels)
    if rng.random() < 0.35:
        steps.append(label + "-")
        if label in present:
            saw_remove_existing = True
            present.discard(label)
        else:
            saw_remove_missing = True
    else:
        focal = rng.randint(1, 9)
        steps.append(f"{label}={focal}")
        if label in present:
            saw_replace = True
        else:
            present.add(label)

assert saw_replace and saw_remove_existing and saw_remove_missing
text = ",".join(steps) + "\n"
pathlib.Path(__file__).with_name("input.txt").write_bytes(text.encode())
