# robot-simulator

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/robot-simulator` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 18

## Behavior

`make_robot(x: s64, y: s64, direction: Direction) -> Robot` makes a robot at `x`, `y` facing `direction`, one of `NORTH`, `EAST`, `SOUTH` or `WEST`. `follow_instructions(robot: *Robot, instructions: string)` runs each letter of `instructions` on it: `R` turns right, `L` turns left, and `A` advances one step in the direction it faces (north adds 1 to `y`, east to `x`, south subtracts 1 from `y`, west from `x`). `Robot` has members `x`, `y` and `direction`.

## Cases

The exercise's 18 test cases, each a starting position and direction, instructions, and the expected position and direction: (0, 0, NORTH) with none gives (0, 0, NORTH); (-1, -1, SOUTH) with none gives (-1, -1, SOUTH); (0, 0, NORTH) "R" gives (0, 0, EAST); (0, 0, EAST) "R" gives (0, 0, SOUTH); (0, 0, SOUTH) "R" gives (0, 0, WEST); (0, 0, WEST) "R" gives (0, 0, NORTH); (0, 0, NORTH) "L" gives (0, 0, WEST); (0, 0, WEST) "L" gives (0, 0, SOUTH); (0, 0, SOUTH) "L" gives (0, 0, EAST); (0, 0, EAST) "L" gives (0, 0, NORTH); (0, 0, NORTH) "A" gives (0, 1, NORTH); (0, 0, SOUTH) "A" gives (0, -1, SOUTH); (0, 0, EAST) "A" gives (1, 0, EAST); (0, 0, WEST) "A" gives (-1, 0, WEST); (7, 3, NORTH) "RAALAL" gives (9, 4, WEST); (0, 0, NORTH) "LAAARALA" gives (-4, 1, WEST); (2, -7, EAST) "RRAAAAALA" gives (-3, -8, SOUTH); (8, 4, SOUTH) "LAAARRRALLLL" gives (11, 5, NORTH).

## Output

`main` runs every case, prints the starting and final state of a few robots, then `robot-simulator: 18 tests passed`.