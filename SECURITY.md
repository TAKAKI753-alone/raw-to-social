# Security

`raw-to-social` processes photos locally. The exporter does not use the network, does not upload images, and does not write metadata it did not receive. The DSH plugin only registers a bundled skill; it makes no network requests.

## Reporting a vulnerability

Please report security issues privately through the repository's **Security → Report a vulnerability** advisory tab once the repository is public. Avoid opening a public issue with an exploitable payload or a private photo.

Include the version, platform, a minimal reproduction and the potential impact. Do not attach real RAW files unless needed; a synthetic fixture is preferred.

## Scope and known limitations

- The Python CLI parses untrusted TIFF/RAW structures. It is written with bounds checks and validates embedded JPEGs with Pillow, but it is not a hardened parser for hostile inputs. Do not run it on untrusted files from unknown sources.
- The embedded JPEG is decoded by Pillow; keep Pillow current. A malicious image could exploit a decoder bug, as with any image tool.
- The `--force` flag overwrites output files by design. Without it, existing outputs abort the run.
- Metadata is stripped by default, but the original RAW remains untouched on disk and still contains its metadata. This tool does not sanitise the originals.
- The DSH plugin loads alongside other third-party plugins in a profile. Third-party plugins run with your permissions; this repository cannot audit them.

## Release hygiene

- No tokens, credentials or personal photos belong in the repository or its release assets.
- The npm tarball must not contain local outputs, `select/`, `qa/`, test photos or build caches; `npm pack --dry-run` is part of CI.
