#!/usr/bin/env python3
"""
Drop sources the inbox-desktop build doesn't need from generated-sources.json:
Playwright browsers, and Electron zips, headers and cache symlinks for
versions other than the one inbox-desktop pins.

Usage: prune-generated-sources.py <generated-sources.json> <inbox-desktop/package.json> \
           <pnpm-workspace.yaml>

pnpm-workspace.yaml resolves `catalog:` versions in package.json.
"""

import json
import re
import sys

import yaml


def electron_version(package_json_path: str, workspace_path: str) -> str:
    with open(package_json_path, encoding="utf-8") as f:
        spec = json.load(f)["devDependencies"]["electron"]
    if spec.startswith("catalog:"):
        with open(workspace_path, encoding="utf-8") as f:
            workspace = yaml.safe_load(f)
        name = spec[len("catalog:"):] or "default"
        if name == "default":
            catalog = workspace.get("catalog") or workspace["catalogs"]["default"]
        else:
            catalog = workspace["catalogs"][name]
        spec = catalog["electron"]
    return spec.lstrip("^~")


def main(sources_path: str, package_json_path: str, workspace_path: str) -> None:
    electron = electron_version(package_json_path, workspace_path)
    if not re.fullmatch(r"[\d.]+", electron):
        sys.exit(f"ERROR: can't use electron version {electron!r}")

    with open(sources_path, encoding="utf-8") as f:
        sources = json.load(f)

    electron_re = re.compile(
        r"electron/releases/download/v([\d.]+)/"
        r"|electronjs\.org/headers/v([\d.]+)/"
        r"|node-gyp/([\d.]+)"
        r"|electron-v([\d.]+)-linux"
        r"|SHASUMS256\.txt-([\d.]+)"
    )

    def keep(entry: dict) -> bool:
        url = entry.get("url", "")
        dest = entry.get("dest", "")
        if "cdn.playwright.dev" in url or "ms-playwright" in dest:
            return False
        for m in electron_re.finditer(json.dumps(entry)):
            if next(v for v in m.groups() if v) != electron:
                return False
        return True

    pruned = [e for e in sources if keep(e)]

    with open(sources_path, "w", encoding="utf-8") as f:
        json.dump(pruned, f, indent=4)
        f.write("\n")

    print(f"Electron {electron}: kept {len(pruned)} of {len(sources)} sources.")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(f"Usage: {sys.argv[0]} <generated-sources.json> <package.json> <pnpm-workspace.yaml>")
    main(sys.argv[1], sys.argv[2], sys.argv[3])
