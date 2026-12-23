# SPDX-License-Identifier: MIT
"""Enforce repository provenance, naming, size, and source-header rules."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path


def forbidden_fragments() -> tuple[str, ...]:
    # Code points keep the policy's excluded vocabulary out of source text.
    return tuple("".join(map(chr, item)) for item in (
        (115, 119, 101), (83, 69, 70, 76, 71), (83, 69, 95),
        (83, 73, 68, 77), (83, 119, 105, 115, 115),
    ))


def violations(root: Path) -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=root, check=True, capture_output=True,
    )
    paths = sorted(set(result.stdout.decode().split("\0")) - {""})
    issues: list[str] = []
    source_suffixes = {".py", ".swift", ".c", ".h", ".sh", ".js", ".mjs", ".ts", ".mts", ".toml", ".yml", ".yaml"}
    fragments = forbidden_fragments()
    pattern = re.compile("|".join(
        re.escape(s) if index == 2 else "(?i:" + re.escape(s) + ")"
        for index, s in enumerate(fragments)
    ))
    for relative in paths:
        path = root / relative
        if not path.exists():
            continue
        if path.is_symlink():
            issues.append(f"{relative}: symlinks require explicit provenance review")
            continue
        if path.stat().st_size > 5_000_000:
            issues.append(f"{relative}: exceeds 5,000,000 bytes")
        if path.suffix.lower() == ".bsp" and not (
            path.parent == root / "tests" / "data"
        ):
            issues.append(f"{relative}: ephemeris data must be in tests/data/")
        if pattern.search(relative):
            issues.append(f"{relative}: excluded filename fragment")
        if path.suffix in source_suffixes:
            content = path.read_text(encoding="utf-8")
            if pattern.search(content):
                issues.append(f"{relative}: excluded source vocabulary")
            if not relative.startswith("Sources/CERFA/"):
                lines = content.splitlines()
                # SwiftPM requires its version directive on the first line.
                header = lines[:2] if relative == "Package.swift" else lines[:1]
                # The ERFA translation keeps its upstream licence instead of ours.
                licence = "BSD-3-Clause" if relative.startswith("typescript/src/erfa/") else "MIT"
                if not any("SPDX-License-Identifier: " + licence in line for line in header):
                    issues.append(f"{relative}: missing leading {licence} SPDX header")
        # Dependency declarations are checked regardless of source suffix.
        if path.name in {"pyproject.toml", "Package.swift", "package.json"} or (
            "requirements" in path.name and path.suffix == ".txt"
        ) or path.suffix == ".lock":
            content = path.read_text(encoding="utf-8").lower()
            if fragments[0] in content or fragments[4].lower() in content:
                issues.append(f"{relative}: excluded dependency")
        if path.name == "package-lock.json":
            # Compare package names only; integrity hashes can contain any letters.
            names = json.loads(path.read_text(encoding="utf-8")).get("packages", {})
            if any(pattern.search(name) for name in names):
                issues.append(f"{relative}: excluded dependency")
    data_files = [p for p in paths if p.endswith(".bsp")]
    if len(data_files) > 1:
        issues.append("tests/data/: at most one ephemeris subset is permitted")
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        issues = violations(args.root.resolve())
    except subprocess.CalledProcessError as error:
        print("Git could not inspect the repository: " + error.stderr.decode().strip())
        return 1
    if issues:
        print("\n".join(issues))
        return 1
    print("Clean-room and repository checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
