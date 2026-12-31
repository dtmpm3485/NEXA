#!/bin/sh
set -eu
cd "$(dirname "$0")"
cpu=$(uname -m)
os=$(uname -s)
if [ -n "${ANDROID_ROOT:-}" ] || [ -e /system/bin/linker64 ] || [ -e /system/bin/linker ]; then
    os=Android
    case "$(getprop ro.product.cpu.abi 2>/dev/null || true)" in
        armeabi*) cpu=armv7l ;;
    esac
fi
case "$os/$cpu" in
    Android/aarch64|Android/arm64) bin=nexa-android-aarch64 ;;
    Android/arm*) bin=nexa-android-armv7a ;;
    Darwin/arm64) bin=nexa-macos-arm64 ;;
    Darwin/x86_64) bin=nexa-macos-x64 ;;
    Linux/aarch64|Linux/arm64) bin=nexa-linux-arm64 ;;
    Linux/x86_64) bin=nexa ;;
    *) echo "Unsupported CPU/OS. Open mobile/NEXA-Mobile.html";exit 1 ;;
esac
if [ "$bin" != nexa ]; then
    cp "$bin" nexa.tmp
    chmod +x nexa.tmp
    ./nexa.tmp --version
    mv nexa.tmp nexa
else
    chmod +x nexa
    ./nexa --version
fi
./nexa examples/modern.nx
