#!/usr/bin/env python3
"""
Point the manifest's pnpm module at the pnpm release WebClients pins.

Usage: sync-pnpm-version.py <me.proton.Mail.yml> <pnpm-lock.yaml>

WebClients pins pnpm in its lockfile (packageManagerDependencies), along with
the integrity of each platform's @pnpm/exe tarball. With any other pnpm, the
offline install fails: pnpm tries to switch to the pinned release and can't
verify it without network access.
"""

import base64
import re
import sys

import yaml

ARCHES = ("x64", "arm64")


def main(manifest_path: str, lock_path: str) -> None:
    with open(lock_path, encoding="utf-8") as f:
        docs = [d for d in yaml.safe_load_all(f) if d]
    env = next(d for d in docs if "packageManagerDependencies" in (d.get("importers", {}).get(".") or {}))
    version = env["importers"]["."]["packageManagerDependencies"]["pnpm"]["version"]
    if not re.fullmatch(r"[\d.]+", version):
        sys.exit(f"ERROR: can't use pnpm version {version!r}")

    with open(manifest_path, encoding="utf-8") as f:
        text = f.read()

    for arch in ARCHES:
        integrity = env["packages"][f"@pnpm/exe.linux-{arch}@{version}"]["resolution"]["integrity"]
        algo, _, digest = integrity.partition("-")
        if algo != "sha512":
            sys.exit(f"ERROR: unexpected integrity for linux-{arch}: {integrity}")
        sha512 = base64.b64decode(digest).hex()
        text, n = re.subn(
            rf"(exe\.linux-{arch}-)[\d.]+(\.tgz\n\s*sha512: )[0-9a-f]+",
            rf"\g<1>{version}\g<2>{sha512}",
            text,
        )
        if n != 1:
            sys.exit(f"ERROR: expected one pnpm linux-{arch} source in {manifest_path}, found {n}")

    with open(manifest_path, "w", encoding="utf-8") as f:
        f.write(text)

    print(f"pnpm {version}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(f"Usage: {sys.argv[0]} <me.proton.Mail.yml> <pnpm-lock.yaml>")
    main(sys.argv[1], sys.argv[2])
