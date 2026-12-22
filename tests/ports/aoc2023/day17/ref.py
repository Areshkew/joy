import heapq
import os
import sys

DIRS = ((0, 1), (1, 0), (0, -1), (-1, 0))  # right, down, left, up


def least_heat(lines, min_run, max_run):
    g = [[int(ch) for ch in row] for row in lines]
    R, C = len(g), len(g[0])
    INF = 10**30
    dist = {}
    pq = []
    # first move: right or down
    for d in (0, 1):
        dr, dc = DIRS[d]
        nr, nc = dr, dc
        if 0 <= nr < R and 0 <= nc < C:
            st = (nr, nc, d, 1)
            cost = g[nr][nc]
            if cost < dist.get(st, INF):
                dist[st] = cost
                heapq.heappush(pq, (cost, nr, nc, d, 1))
    while pq:
        cost, r, c, d, run = heapq.heappop(pq)
        if cost != dist.get((r, c, d, run)):
            continue
        if r == R - 1 and c == C - 1 and run >= min_run:
            return cost
        dr, dc = DIRS[d]
        if run < max_run:
            nr, nc = r + dr, c + dc
            if 0 <= nr < R and 0 <= nc < C:
                ns = (nr, nc, d, run + 1)
                ncost = cost + g[nr][nc]
                if ncost < dist.get(ns, INF):
                    dist[ns] = ncost
                    heapq.heappush(pq, (ncost, nr, nc, d, run + 1))
        if run >= min_run:
            for nd in ((d + 1) % 4, (d + 3) % 4):
                dr2, dc2 = DIRS[nd]
                nr, nc = r + dr2, c + dc2
                if 0 <= nr < R and 0 <= nc < C:
                    ns = (nr, nc, nd, 1)
                    ncost = cost + g[nr][nc]
                    if ncost < dist.get(ns, INF):
                        dist[ns] = ncost
                        heapq.heappush(pq, (ncost, nr, nc, nd, 1))
    raise RuntimeError("no path")


def read_grid(path):
    with open(path, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]
    return lines


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ex = read_grid(os.path.join(here, "example.txt"))
    assert least_heat(ex, 1, 3) == 57
    assert least_heat(ex, 4, 10) == 67
    ex2 = read_grid(os.path.join(here, "example2.txt"))
    assert least_heat(ex2, 1, 3) == 56
    assert least_heat(ex2, 4, 10) == 64
    lines = read_grid(os.path.join(here, "input.txt"))
    a1 = least_heat(lines, 1, 3)
    a2 = least_heat(lines, 4, 10)
    sys.stdout.buffer.write(f"day 17 part 1: {a1}\nday 17 part 2: {a2}\n".encode())


if __name__ == "__main__":
    main()