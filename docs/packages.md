# Packages

How a Joy project uses packages: the files `joy.pkg` and `joy.lock`, and the commands `joy get`, `joy update` and `joy vendor`. Rule 27.7 of `language/spec.md` says how the compiler finds a package.

A package is a folder of Joy files in a Git repository, with a `joy.pkg`. There is no central registry: a project names the URL of each repository.

## joy.pkg

People write this file. Each line is one of these:

```text
name <name>
version <version>                       a package's own version
license <license>
require <name> <version> <url>          a package: its Git URL, or a local folder, and a tag v1.2.3
retract <version> <reason ...>          a bad version of this package; the newest version's list counts
needs <action> <what>                   a right that this package's compile-time code needs
replace <name> <version> [<url>]        use this version, also when it is older or retracted
grant <package> <action> <what>         give a package a right that it needs
```

A name is 1 to 64 letters, digits, `_` and `-`. It cannot be the name of a module of the library.

## joy.lock

`joy get` and `joy update` write this file, and the compiler reads it. It has the exact version, commit and SHA-256 of each package, and the rights that were granted. Keep it in the project's repository. The compiler uses no package whose content has another SHA-256.

## Commands

| Command | What it does |
|---|---|
| `joy get` | Picks one version of each package, downloads what is missing, and writes `joy.lock`. |
| `joy update [<package> ...]` | Shows newer versions with their age, changes, new dependencies and new needs. It changes nothing. |
| `joy update --accept [<package> ...]` | Takes those versions and writes `joy.lock`. |
| `joy vendor` | Copies each package of `joy.lock` to `vendor/`. The compiler then uses that copy. |

- `joy get` takes the lowest version that meets every `require` line of the project and its packages. So a version goes up only when a `require` line, or `joy update`, asks for it.
- `joy update` offers only versions that are at least 7 days old and not retracted. `--min-age <days>` sets another number of days.
- `joy get` runs no code of a package. A build runs a package's compile-time code only with the rights that `joy.pkg` grants.
- Downloaded packages are in the folder of `JOY_STORE`. When it is not set, that is `%LOCALAPPDATA%\joy\store` on Windows and `~/.local/share/joy/store` on Linux and macOS.
