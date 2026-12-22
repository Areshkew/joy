# Game of life

The first line of standard input holds a number g, 0 to 100, and a line break. Then come 1 to 60 lines of the same length, 1 to 60 bytes, each ending with `\n`: the grid. `#` is a live cell and `.` a dead cell.

Run g steps of Conway's game of life and write the grid after them, in the same form. In each step, all cells change at once: a live cell with 2 or 3 live neighbours stays live, other live cells die; a dead cell with exactly 3 live neighbours becomes live. The neighbours of a cell are the up to 8 cells around it. Cells outside the grid are always dead; the grid does not wrap around.

Example input:

```
1
.....
..#..
..#..
..#..
.....
```

Output:

```
.....
.....
.###.
.....
.....
```
