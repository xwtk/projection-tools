#!/usr/bin/env bash
# Toolchain for a package build on a GitHub runner: mksh (the unit's shell), zip, and Android SDK
# build-tools 34 + platform 34 (aapt, d8, zipalign, apksigner) and NDK r27d (27.3.13750724).
# Exports ANDROID_SDK, BUILD_TOOLS, PLATFORM_JAR and NDK_R27D, and puts build-tools on PATH.
set -euo pipefail
sudo apt-get update -qq
sudo apt-get install -y -qq --no-install-recommends mksh zip > /dev/null
SDK=${ANDROID_SDK_ROOT:-$ANDROID_HOME}
NDK_VER=27.3.13750724
PKGS=("platforms;android-34" "build-tools;34.0.0")
[ -x "$SDK/ndk/$NDK_VER/toolchains/llvm/prebuilt/linux-x86_64/bin/clang" ] || PKGS+=("ndk;$NDK_VER")
# yes ends on SIGPIPE once sdkmanager is done; that is not a failure.
{ yes || true; } | "$SDK/cmdline-tools/latest/bin/sdkmanager" --install "${PKGS[@]}" > /dev/null
{
    echo "ANDROID_SDK=$SDK"
    echo "BUILD_TOOLS=$SDK/build-tools/34.0.0"
    echo "PLATFORM_JAR=$SDK/platforms/android-34/android.jar"
    echo "NDK_R27D=$SDK/ndk/$NDK_VER"
} >> "$GITHUB_ENV"
echo "$SDK/build-tools/34.0.0" >> "$GITHUB_PATH"
