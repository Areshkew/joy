# Security

## Report a problem

Report it in private, not in a public issue:
[open a private report](https://github.com/Areshkew/joy/security/advisories/new).
Say what `joyc version` prints, or which commit you used, on which system, and give the smallest program or input that shows the problem.

## What is supported

The newest release. A problem is fixed on the branch `main`, and a new release has the correction.

## What counts as a security problem

- Compile-time code (`#run`, `#insert`, `build.joy`) that does an action the [specification](docs/language/spec.md) denies in 22.8 to 22.12. Examples are a write to a file, a read outside its folder, a start of a process, or use of the network.
- A source file that makes `joyc` write outside its own memory, or run code that is in the file, while it checks or builds.
- A package that `joyc get` accepts although its content does not match `joy.lock`.
- Input that makes a procedure of the standard library write outside its memory or give a wrong result where security depends on it. Examples are the random bytes for keys, hashes and paths.
- A wrong program: `joyc` leaves out a check that the specification promises.

## What does not

- A crash of `joyc` with an internal error on a wrong program. Please report it as a normal issue.
- A program that is unsafe because its author turned the checks off with `--no-check` or `#no_bounds_check`.
- `joyc run` and `joyc test`: they run the program with all your rights, as any program.
