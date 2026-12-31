# Compatibility

This page says what holds from version 0.1.0 on.

A program that builds with one version of Joy also builds with every later version, and does the same. This is true for a program that follows the [rules of the language](language/spec.md) and uses the names of the [library page](../lib/std/README.md).

## What stays

- **The language.** What the rules allow stays allowed and means the same.
- **The library.** A procedure keeps its name, its results, and its parameters with their names, order and default values. A type keeps its members. A new version can add parameters after the last one, when they have default values. It can also add members after the last one. A new member that is zero means what held before.
- **Error codes.** `E0401` always means the same mistake.
- **Projects.** A later version reads the `build.joy`, `joy.pkg` and `joy.lock` of an earlier one. The commands of `joyc help` and the options of `joyc help <command>` stay. Only the first release, 0.1.0, had another name for the command: `joy`.
- **C.** Procedures with `#c_abi`, and the structs that they use, fit the C compiler of the system.

## What can change

- What a program does where the rules say that the result is undefined. The list is at the end of section 9.
- How fast a program is, how much memory it takes, and how large its file is.
- The words of messages, warnings and stack traces, and what `--ir` and `--time` print.
- The way in which one Joy procedure calls another. So do not link object files of different versions, except through `#c_abi`.
- Names that a program can reach in the library, but that its page does not list.
- What `print` writes for a struct of the library, and the size of the struct, when it gets a new member.

## New names

A new version can add names. They do not stand in the way of yours:

- A name that your program declares hides one of the runtime, such as `print`, and the name of a type that is newer than your program.
- You reach the names of a module only through the name that you gave it at the import.

In three rare cases a new name or value can still stop a build:

- a `switch` with `#all_cases` over an enum of the library that gets a new value;
- `using` on a struct of the library that gets a member with a name that you use too;
- a procedure of the library as a value, `f := net.connect`, when it gets a new parameter.

## Exceptions

A version can break a program for one of these reasons only. The notes of the version then say so.

- A security problem has no other solution.
- The compiler or the library did not do what the rules or the library page say.
- The rules have a mistake, or say two things that cannot both be true.

Two changes had another reason. In 0.1.1 and before, `_` was a name like others. From 0.2.0 on it stands for a value that the program does not use, so it can be declared many times and never read. These programs stop to build:

- one that reads a variable, a parameter or another name `_` (E0429);
- one that gives an argument by that name, as in `f(_ = 5)` (E0535);
- one that sets `_` to something with no type of its own, as in `_ = null;`.

Give the variable another name there.

From 0.2.0 on, more procedures of the library that can fail are `#must_use`: a call that drops the error, or the `bool` after a value, does not build (E0623). An example is `net.send(s, text);`. Test the result, or write `_ = net.send(s, text);` where a failure does not matter. Both changes were made once, while Joy was new.

## The version that a project needs

The line `joy v0.1.0` in [joy.pkg](packages.md) says that a project or a package needs that version of Joy or a later one. An older compiler then says so, in place of errors about things that it does not know.
