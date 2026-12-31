#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
bin="${ANDROID_NDK_ROOT:?Set ANDROID_NDK_ROOT}/toolchains/llvm/prebuilt/linux-x86_64/bin"
make -B embedded.hpp
for arch in aarch64 armv7a; do
  case "$arch" in
    aarch64) triplet=aarch64-linux-android;;
    armv7a) triplet=armv7a-linux-androideabi;;
  esac
  "$bin/${triplet}24-clang++" -std=c++17 -Oz -static-libstdc++ -Wno-unqualified-std-cast-call -s -fno-rtti -Wl,-z,max-page-size=16384 nexa.cpp -ldl -o "nexa-android-$arch"
done
