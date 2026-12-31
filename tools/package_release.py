#!/usr/bin/env python3
"""Build per-platform release zips: dist/nexa-<platform>.zip

Each zip contains a single top-level NEXA/ directory, which is the layout
install.sh / install.ps1 expect:

    NEXA/nexa        (nexa.exe on windows-x64)
    NEXA/tools/  NEXA/registry/  NEXA/demos/  NEXA/editor/
    NEXA/START.md  README.md  LIBRARIES.md  API.md  EXTRA.md
    NEXA/USAGE.md  MISSING.md  INSTALL.md

Usage:
    python3 tools/package_release.py [--dist DIR] [--only PLATFORM,...]
                                     [--allow-missing]

Binaries are taken from the repository root as-is (build them first);
this script never compiles anything. A SHA256SUMS.txt is written to dist/.
"""
import argparse
import hashlib
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# platform -> (binary in repo root, name inside the zip)
PLATFORMS = {
    "linux-x64": ("nexa", "nexa"),
    "linux-arm64": ("nexa-linux-arm64", "nexa"),
    "macos-arm64": ("nexa-macos-arm64", "nexa"),
    "macos-x64": ("nexa-macos-x64", "nexa"),
    "windows-x64": ("nexa.exe", "nexa.exe"),
    "android": ("nexa-android-aarch64", "nexa"),
    "android-armv7a": ("nexa-android-armv7a", "nexa"),
}

DIRS = ["tools", "registry", "demos", "editor"]
DOCS = ["START.md", "README.md", "LIBRARIES.md", "API.md", "EXTRA.md",
        "USAGE.md", "MISSING.md", "INSTALL.md"]
SKIP_DIRS = {"__pycache__", ".git"}
SKIP_SUFFIXES = {".pyc", ".pyo"}


def iter_files():
    """Yield (source path, path inside zip) for the shared payload."""
    for d in DIRS:
        base = ROOT / d
        if not base.is_dir():
            raise SystemExit(f"missing directory: {base}")
        for p in sorted(base.rglob("*")):
            if not p.is_file():
                continue
            if SKIP_DIRS & set(p.relative_to(ROOT).parts):
                continue
            if p.suffix in SKIP_SUFFIXES:
                continue
            if p == Path(__file__).resolve():
                pass  # package_release.py itself ships; harmless
            yield p, "NEXA/" + p.relative_to(ROOT).as_posix()
    for doc in DOCS:
        p = ROOT / doc
        if p.is_file():
            yield p, "NEXA/" + doc


def add(zf, src, arcname, executable=False):
    info = zipfile.ZipInfo(arcname)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (0o755 if executable else 0o644) << 16
    zf.writestr(info, src.read_bytes())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dist", default=str(ROOT / "dist"),
                    help="output directory (default: <root>/dist)")
    ap.add_argument("--only", default="",
                    help="comma-separated platforms (default: all)")
    ap.add_argument("--allow-missing", action="store_true",
                    help="skip platforms whose binary is missing")
    args = ap.parse_args()

    platforms = ([p.strip() for p in args.only.split(",") if p.strip()]
                 or list(PLATFORMS))
    unknown = [p for p in platforms if p not in PLATFORMS]
    if unknown:
        raise SystemExit(f"unknown platform(s): {', '.join(unknown)} "
                         f"(known: {', '.join(PLATFORMS)})")

    dist = Path(args.dist)
    dist.mkdir(parents=True, exist_ok=True)
    payload = list(iter_files())
    sums = []
    for platform in platforms:
        binary, inner = PLATFORMS[platform]
        src = ROOT / binary
        if not src.is_file():
            if args.allow_missing:
                print(f"skip {platform}: {binary} not found")
                continue
            raise SystemExit(f"missing binary for {platform}: {src} "
                             "(build it first, or use --allow-missing)")
        out = dist / f"nexa-{platform}.zip"
        with zipfile.ZipFile(out, "w") as zf:
            add(zf, src, f"NEXA/{inner}", executable=True)
            for p, arc in payload:
                add(zf, p, arc)
        digest = hashlib.sha256(out.read_bytes()).hexdigest()
        sums.append(f"{digest}  {out.name}")
        print(f"{out.name}\t{out.stat().st_size} bytes\t{digest[:16]}...")
    if sums:
        (dist / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n")
        print(f"SHA256SUMS.txt\t{len(sums)} entries")
    return 0


if __name__ == "__main__":
    sys.exit(main())
