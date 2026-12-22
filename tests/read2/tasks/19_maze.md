# Maze

Standard input holds 1 to 100 lines of the same length, 1 to 100 bytes, each ending with `\n`: a maze. `#` is a wall, `.` is open, `S` is the start and `E` the end; there is exactly one `S` and one `E`. A step goes from a cell to the cell above, below, left or right of it, when that cell is not a wall and is inside the maze.

Write two lines:

1. the smallest number of steps from `S` to `E`, or `-1` when `E` cannot be reached,
2. `reachable <r>`, where r is the number of cells that can be reached from `S`, counting `S` itself.

Example input:

```
S.#.
.##E
....
```

Output:

```
6
reachable 9
```
