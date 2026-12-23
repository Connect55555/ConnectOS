# Package format (version 1)

A package is a zstd-compressed tar file named
`NAME-VERSION-RELEASE-ARCH.cpkg.tar.zst`. Its first member is
`.CPKG/manifest.json`; the files follow, with paths relative to `/`.

## Making one

Install a program into an empty directory (`DESTDIR`), describe it, and pack:

```toml
# nano.toml
name = "nano"
version = "9.2"
release = 1
description = "Small, friendly text editor for the terminal"
homepage = "https://www.nano-editor.org/"
license = "GPL-3.0-or-later"
category = "Utility"
depends = ["ncurses>=6.5"]
```

```
cpkg build nano.toml DESTDIR -o packages/
```

The same input always gives the same file.

## Fields

| Field | Meaning |
|---|---|
| `name` | Lower-case letters, digits and `+ . _ -` |
| `version`, `release` | Upstream version, and a number that grows when only the packaging changes |
| `arch` | `x86_64` (default) or `any` |
| `description`, `homepage`, `license`, `category` | Shown to the user |
| `depends` | `"name"` or `"name>=1.2"`, with `>= <= = > <` |
| `provides` | Other names this package satisfies, for example `"www-browser"` |
| `conflicts` | Packages that cannot be installed together with it |
| `format`, `installed_size`, `files` | Written by `cpkg build` |

`files` lists every file, directory and symbolic link with its mode, size and
SHA-256. A package whose contents differ from this list is refused.

Versions compare number by number (`1.10` is newer than `1.9`). `~` marks
something older: `1.0~rc1` comes before `1.0`. A dependency on
`connectos>=0.1.0` asks for a ConnectOS version.

## Rules

* Only regular files, directories and symbolic links. No devices, hard links or
  install scripts.
* Only below `/usr`, `/etc`, `/opt`, `/var` and `/boot`, not in `/usr/local`,
  and never through a symbolic link.
* System users go into `/usr/lib/sysusers.d`, directories in `/var` or `/run`
  into `/usr/lib/tmpfiles.d`.
