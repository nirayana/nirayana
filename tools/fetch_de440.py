# SPDX-License-Identifier: MIT
"""Retrieve pinned official JPL ephemerides into an external user cache."""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import tempfile
from types import MappingProxyType
import urllib.request

JPL_URL = "https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/"
# Recorded from the first official JPL HTTPS downloads on 2026-09-21.
PINS = MappingProxyType({
    "de440.bsp": (119799808, "a4ce9bf9b3282becc9f4b2ac3cebe03a2ae7599981aabd7265fd8482fff7c4b5"),
    "de440s.bsp": (32726016, "c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2"),
})


class IntegrityError(ValueError):
    """A downloaded or cached kernel does not match its recorded pin."""


def verify(path: Path, size: int, digest: str) -> None:
    """Verify exact size and SHA-256; a bad existing cache is never overwritten."""
    actual_size = path.stat().st_size
    if actual_size != size:
        raise IntegrityError(f"{path.name}: expected {size} bytes, found {actual_size}; remove the bad cache file and retry")
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
    if checksum.hexdigest() != digest:
        raise IntegrityError(f"{path.name}: SHA-256 mismatch; remove the bad cache file and investigate the download")


def default_cache() -> Path:
    # A relative XDG_CACHE_HOME is invalid by its specification, and would depend on the current folder.
    location = Path(os.environ.get("XDG_CACHE_HOME", ""))
    return (location if location.is_absolute() else Path.home() / ".cache") / "nirayana"


def fetch(name: str = "de440.bsp", cache: Path | None = None) -> Path:
    """Return a verified cache path, downloading atomically if absent."""
    if name not in PINS:
        raise ValueError(f"unknown kernel {name!r}; select one of {tuple(PINS)}")
    cache = (cache or default_cache()).expanduser().resolve()
    repository = Path(__file__).resolve().parents[1]
    if cache == repository or repository in cache.parents:
        raise ValueError("large ephemerides must be cached outside the repository")
    cache.mkdir(parents=True, exist_ok=True)
    destination = cache / name
    size, digest = PINS[name]
    if destination.exists():
        verify(destination, size, digest)
        return destination
    descriptor, temp_name = tempfile.mkstemp(prefix=f".{name}.", suffix=".part", dir=cache)
    temporary = Path(temp_name)
    try:
        with os.fdopen(descriptor, "wb") as output:
            request = urllib.request.Request(JPL_URL + name, headers={"User-Agent": "Nirayana/0.1"})
            with urllib.request.urlopen(request, timeout=120) as response:
                announced = response.headers.get("Content-Length")
                if announced is not None and int(announced) != size:
                    raise IntegrityError(f"JPL announced {announced} bytes for {name}; pin requires {size}")
                total = 0
                while chunk := response.read(1024 * 1024):
                    total += len(chunk)
                    if total > size:
                        raise IntegrityError(f"{name}: download exceeds the pinned size {size}")
                    output.write(chunk)
        verify(temporary, size, digest)
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kernel", nargs="?", choices=tuple(PINS), default="de440.bsp")
    parser.add_argument("--cache", type=Path, default=default_cache())
    args = parser.parse_args()
    try:
        print(fetch(args.kernel, args.cache))
    except (OSError, ValueError) as error:
        parser.exit(1, f"error: {error}\n")


if __name__ == "__main__":
    main()
