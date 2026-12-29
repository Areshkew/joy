# Packages

How a Joy project uses packages: the files `joy.pkg` and `joy.lock`, and the commands `joyc get`, `joyc update`, `joyc audit` and `joyc vendor`. Rule 27.7 of `language/spec.md` says how the compiler finds a package.

A package is a folder of Joy files in a Git repository, with a `joy.pkg`. There is no central registry: a project names the URL of each repository.

## joy.pkg

People write this file. Each line is one of these:

```text
name <name>
version <version>                       a package's own version
license <license>
joy <version>                           the oldest version of Joy that can build this
require <name> <version> <url>          a package: its Git URL, or a local folder, and a tag v1.2.3
retract <version> <reason ...>          a bad version of this package; the newest version's list counts
needs <action> <what>                   a right that this package's compile-time code needs
replace <name> <version> [<url>]        use this version, also when it is older or retracted
grant <package> <action> <what>         give a package a right that it needs
key <type> <key>                        a public SSH key that signs this package's versions
advisories <url>                        a list of versions with known problems
accept <id> <reason ...>                go on with a problem of such a list
audit stop                              a known problem stops the build; without this line, the build warns
```

With `joy v0.2.0` in a `joy.pkg`, an older Joy stops and says which version it needs. `joyc version` prints the one that you have.

The right `c <library>` lets the `#run` code of a package call the C library with that name, when you build with `--allow-c`. The package has the line `needs c sqlite3`, and your project `grant <package> c sqlite3`. C code can do anything on your computer, so look at the package first.

A name is 1 to 64 letters, digits, `_` and `-`. It cannot be the name of a module of the library.

A local folder such as `../shapes` starts at the folder of the project that uses it.

## joy.lock

`joyc get`, `joyc update` and `joyc audit` write this file, and the compiler reads it. It has the exact version, commit and SHA-256 of each package, its signing keys, its known problems, and the rights that were granted. Keep it in the project's repository. The compiler uses no package whose content has another SHA-256.

## Commands

| Command | What it does |
|---|---|
| `joyc get` | Picks one version of each package, downloads what is missing, and writes `joy.lock`. |
| `joyc update [<package> ...]` | Shows newer versions with their age, changes, new dependencies and new needs. It changes nothing. |
| `joyc update --accept [<package> ...]` | Takes those versions and writes `joy.lock`. |
| `joyc audit` | Looks for known problems of the packages of `joy.lock`, and writes them there. The exit code is 1 if there are some. |
| `joyc vendor` | Copies each package of `joy.lock` to `vendor/`. The compiler then uses that copy. |

- `joyc get` takes the lowest version that meets every `require` line of the project and its packages. So a version goes up only when a `require` line, or `joyc update`, asks for it.
- `joyc update` offers only versions that are at least 7 days old and have no known problem. `--min-age <days>` sets another number of days.
- `joyc get` runs no code of a package. A build runs a package's compile-time code only with the rights that `joy.pkg` grants.
- Downloaded packages are in the folder of `JOY_STORE`. When it is not set, that is `%LOCALAPPDATA%\joy\store` on Windows and `~/.local/share/joy/store` on Linux and macOS.
- A package has at most 20,000 files and 256 MB, and a path in it has at most 200 bytes. The history of its repository, which Git downloads too, has no limit.

## Files that a package reads while it is compiled

A `#run` of a package can read the files of the package. Their names start with `packages/<name>/`, wherever the package is on the computer:

```joy
os :: #import "std/os";

load :: (path: string) -> string {
    text, ok := os.read_file(path);
    assert(ok, path);
    return text;
}

COLORS :: #run load("packages/image/data/colors.txt");
```

While you work on the package, it is no package but a folder of your project, and its files have other names. `#caller_location` knows the right one in both cases:

```joy
this_file :: (place: SourceLocation = #caller_location) -> string { return place.file; }

COLORS :: #run load(os.join(os.dir_name(this_file()), "data/colors.txt"));
```

## Known problems

An advisory list is a Git repository with a file `advisories.txt`. Anyone can keep one: a company, a group of authors or a single person. A project names the lists that it trusts, with `advisories` lines in its `joy.pkg`. There is no list that every project uses.

Each entry of a list starts with an `advisory` line:

```text
advisory IMG-2026-1
package https://example.com/image
versions v1.0.0 v1.2.3
procedure decode_png
text A damaged file writes outside its buffer.
```

- `versions` has the first version with the problem, and the first one without it. When no version is without it yet, the second one is left out. An entry can have several such lines.
- `procedure` names a procedure with the problem, one on each line. Without such a line, the whole package has it.

A version that its author retracted has a known problem too, and needs no list.

`joyc get`, `joyc update` and `joyc audit` read the lists and write what they find to `joy.lock`. A build then needs no network. `joyc build` and `joyc test` know which procedures are in the program, so they report a problem only when the program can call one of its procedures:

```text
joyc: warning: the program calls 'decode_png' of package 'image', which has a known problem: IMG-2026-1: A damaged file writes outside its buffer.
```

With `audit stop` in `joy.pkg` this is an error, and no program is written. An `accept` line says that the project knows a problem and goes on with it. `joyc run` and `joyc check` do not report known problems.

## Signed packages

An author can sign the versions of a package with an SSH key. Then someone who gets into the account of the repository, but does not have the key, cannot publish a version.

The author adds the public key to the package's `joy.pkg`, from a file such as `~/.ssh/id_ed25519.pub`:

```text
key ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAI...
```

Then Git signs each version tag with that key:

```text
git config gpg.format ssh
git config user.signingkey ~/.ssh/id_ed25519.pub
git tag -s v1.2.0 -m v1.2.0
```

- The first time that a project gets the package, `joyc get` checks the signature against the keys in the package's `joy.pkg`. It writes these keys to `joy.lock`.
- A later version must have a signature of a key in `joy.lock`. Otherwise `joyc get` and `joyc update` stop.
- To change a key, publish a version with the new key in `joy.pkg`, and sign it with the old one.
- When an author has lost the key, the project can remove the `key` lines of the package from `joy.lock`. Then `joyc get` trusts the keys of its `joy.pkg` again.

The check needs `ssh-keygen`, which Git for Windows, macOS and most Linux systems have.
