# Security of packages and updates

## What is protected against

| Attack or accident | Protection | Tested |
|---|---|---|
| A package is changed on the server or on the way | SHA-256 from the signed list, and one per file | yes |
| The package list is changed | Ed25519 signature, checked on every use | yes |
| A list signed with another key | Only keys configured for that repository count | yes |
| An old list with known holes is sent again (replay) | Growing serial number | yes |
| The server never shows new updates (freeze) | Lists expire | yes |
| A `testing` list is passed off as `stable` | The channel is part of the signed list | yes |
| Unencrypted servers or redirects to them | HTTPS only (plain HTTP only from the same computer) | yes |
| A package writes outside its area, or through links | Path rules, checked before anything is written | yes |
| A package runs code while installing | Packages have no scripts | by design |
| Power cut during installation | Transaction with rollback | yes, at every step |

Results: `TEST_RESULTS.md`.

What it cannot protect against: a stolen private key, a malicious program that
was signed by mistake, and package files that you install directly
(`cpkg install ./file.cpkg.tar.zst` warns about this).

## Keys

* One Ed25519 key pair signs the package lists. The **public** key is in
  `config/common/cpkg/keys/connectos.pem` and in every ConnectOS image.
* The **private** key is on the maintainer's computer only, readable by root
  only, outside every Git repository. `.gitignore` blocks key files as a second
  safeguard.
* Keep an offline copy of it, for example on a USB stick in a drawer. If it is
  lost, installed systems cannot be updated; a new key would have to be
  installed by hand.

**Changing the key.** A repository may trust several keys. Ship the new public
key in an update signed with the old one, wait until systems have it, then sign
with the new one and remove the old key in a later update.

**If the key is stolen.** Stop publishing, announce it, and publish the new
public key with instructions. An update signed with the stolen key cannot be
used to recover, because the thief can sign one too.

## Reporting a problem

Please use "Report a vulnerability" under the repository's Security tab if it is
offered, or open an issue without details and ask for a private contact.
