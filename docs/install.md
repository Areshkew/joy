# Install

Joy is one folder, `joy`, with the compiler, its library and the licences. It needs nothing else: no other compiler, no SDK and no Python. The download has about 1 MB, and the folder 3 MB. To remove Joy, delete the folder. Only [packages](packages.md) that you fetch are elsewhere: in `%LOCALAPPDATA%\joy` on Windows, and in `~/.local/share/joy` on Linux and macOS.

## Windows

For Windows 10 and 11 on x64. It also runs on Windows for arm64, which translates it. In PowerShell:

```text
$v = "0.2.0"
Invoke-WebRequest "https://github.com/Areshkew/joy/releases/download/v$v/joy-$v-windows-x64.zip" -OutFile joy.zip
Expand-Archive joy.zip $HOME
[Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";$HOME\joy", "User")
```

Open a new terminal:

```text
joyc version
```

The program has no signature yet, so Windows can warn about it, and Defender can take it for malware by mistake. `SHA256SUMS`, next to the downloads, has the SHA-256 of each one: compare it with `Get-FileHash joy.zip`.

## Linux

For x64 and arm64, with glibc 2.31 or newer: Ubuntu 20.04, Debian 11, Fedora, openSUSE, Arch Linux, Amazon Linux 2023 and later ones. `joyc` does not start on Alpine Linux, which has another C library, but the programs that it makes run there.

```text
v=0.2.0
curl -L https://github.com/Areshkew/joy/releases/download/v$v/joy-$v-linux-x64.tar.gz | tar -xz -C ~
echo 'export PATH="$HOME/joy:$PATH"' >> ~/.bashrc
```

On arm64 the name ends in `linux-arm64.tar.gz`. Version 0.2.0 was not tested there. If your shell is zsh, write `~/.zshrc` in place of `~/.bashrc`. Open a new terminal and run `joyc version`.

## macOS

For Macs with Apple silicon, with macOS 15 or newer. Version 0.2.0 was not tested there; 0.1.1 was:

```text
v=0.2.0
curl -L https://github.com/Areshkew/joy/releases/download/v$v/joy-$v-macos-arm64.tar.gz | tar -xz -C ~
echo 'export PATH="$HOME/joy:$PATH"' >> ~/.zprofile
```

Use the terminal for the download. macOS blocks programs that came through a browser and that Apple has not checked. If you did use one, this takes the mark away: `xattr -dr com.apple.quarantine ~/joy`.

## VS Code

The extension colors Joy code, shows errors while you type, and completes names. Get it from the same release, with this in the terminal, on Linux and macOS:

```text
v=0.2.0
curl -LO https://github.com/Areshkew/joy/releases/download/v$v/joy-$v.vsix
code --install-extension joy-$v.vsix
```

On Windows, in PowerShell:

```text
$v = "0.2.0"
Invoke-WebRequest "https://github.com/Areshkew/joy/releases/download/v$v/joy-$v.vsix" -OutFile joy.vsix
code --install-extension joy.vsix
```

It uses the `joyc` on your `PATH`. [Editors](../editors/vscode/README.md) has the settings, and tells how other editors use the language server.

## A newer version

Delete the folder `joy`, and unpack the new one in its place.

## From the source

You need Git and Python 3. On Windows, use Git Bash. This builds the compiler from its assembly source, in under a minute:

```text
git clone https://github.com/Areshkew/joy
cd joy
bash .github/setup.sh
```

The compiler is then `build/joyc/joyc.exe`, or `build/joyc/joyc` on Linux. It looks for its library, `lib/`, from its own folder upwards, so leave it inside the folder of the repository.

That works on x64. A Mac, or a machine with Linux on arm64, gets its first compiler from one of these. Build it there, and copy it to `build/joyc/joyc` in a clone on the other machine:

```text
build/joyc/joyc.exe build --target macos-arm64 -o joyc-mac
build/joyc/joyc.exe build --target linux-arm64 -o joyc-arm
```
