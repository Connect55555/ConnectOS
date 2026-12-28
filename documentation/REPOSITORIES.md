# Package repositories

A repository is a directory on any HTTPS server, one per channel (`stable`,
`testing`). The official one lives in
[ConnectOS-Update](https://github.com/Connect55555/ConnectOS-Update).

```
stable/
  index.json      signed package list
  system.json     signed information about system updates (OTA_UPDATES.md)
  packages/       the .cpkg.tar.zst files (or elsewhere, see base_url)
```

## Configuration

One file per repository in `/etc/cpkg/repos.d/`:

```toml
name = "connectos"
url = "https://example.org/{channel}"
keys = ["/etc/cpkg/keys/connectos.pem"]
priority = 500          # higher wins
enabled = true
```

The channel is set in `/etc/cpkg/cpkg.toml`. If several repositories offer a
package, only the one with the highest priority counts, even if another has a
newer version.

## The signed list

`index.json` holds the list (base64) and its Ed25519 signatures in one file, so
the two can never get out of step. The list contains:

* `repo`, `channel`, `arch`: must match what the client asked for;
* `serial`: grows with every publication. The client remembers the highest one
  and refuses anything older;
* `created`, `expires`: an expired list is not used, so an attacker cannot hide
  updates for ever;
* `packages`: each package's metadata, file name, size and SHA-256;
* `base_url` (optional): where the package files are, for example a GitHub
  release. It is covered by the signature.

## Publishing

The official repository is published with one command. It signs the list,
uploads the packages to a release of ConnectOS-Update, compares the uploaded
files with the signed checksums, and only then publishes the list:

```
scripts/build-packages.py                 # build what changed
tests/packages-test.sh REPO-DIR           # install and remove every package
scripts/publish-packages.sh               # or --sign-only before the list expires
```

For a repository of your own:

```
cpkg repo keygen PRIVATE.pem PUBLIC.pem          # once
cpkg repo index stable --name connectos --channel stable --key PRIVATE.pem --days 90
```

Upload the package files first and `index.json` last. The list must be signed
again before it expires, even if nothing changed.
