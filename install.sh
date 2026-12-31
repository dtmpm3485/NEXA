#!/bin/sh
# NEXA installer: detects OS/arch and installs the matching build.
set -eu
REPO="${NEXA_REPO:-dtmpm3485/NEXA}"
BASE="${NEXA_BASE_URL:-https://github.com/$REPO/releases/latest/download}"
BASE="${BASE%/}"
os="$(uname -s)"
arch="$(uname -m)"
platform=""
case "$os" in
  Linux)
    if [ -n "${TERMUX_VERSION:-}" ] || [ -d /data/data/com.termux ]; then
      case "$arch" in
        aarch64|arm64) platform="android" ;;
        armv7l|armv8l) platform="android-armv7a" ;;
      esac
    else
      case "$arch" in
        x86_64|amd64) platform="linux-x64" ;;
        aarch64|arm64) platform="linux-arm64" ;;
      esac
    fi
    ;;
  Darwin)
    case "$arch" in
      arm64) platform="macos-arm64" ;;
      x86_64) platform="macos-x64" ;;
    esac
    ;;
esac
if [ -z "$platform" ]; then
  echo "未対応の環境です: $os $arch" >&2
  exit 1
fi
dest="${NEXA_HOME:-$HOME/.nexa}"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
echo "NEXA ($platform) をダウンロード中..."
curl -fsSL "$BASE/nexa-$platform.zip" -o "$tmp/nexa.zip"
mkdir -p "$dest"
if command -v unzip >/dev/null 2>&1; then
  unzip -oq "$tmp/nexa.zip" -d "$tmp/unpacked"
else
  python3 -m zipfile -e "$tmp/nexa.zip" "$tmp/unpacked"
fi
rm -rf "$dest/NEXA"
cp -r "$tmp/unpacked/NEXA" "$dest/NEXA"
chmod +x "$dest/NEXA/nexa"
if [ -n "${PREFIX:-}" ] && [ -d "$PREFIX/bin" ]; then
  bindir="$PREFIX/bin"
else
  bindir="$HOME/.local/bin"
  mkdir -p "$bindir"
fi
ln -sf "$dest/NEXA/nexa" "$bindir/nexa"
echo "インストール完了: $bindir/nexa"
case ":$PATH:" in
  *":$bindir:"*) ;;
  *) echo "PATH に $bindir を追加してください: export PATH=\"$bindir:\$PATH\"" ;;
esac
"$bindir/nexa" --help >/dev/null 2>&1 || true
echo "使い方: nexa demos/offline.nx （$dest/NEXA 内）"
