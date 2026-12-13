#!/usr/bin/env bash
# Builds one package repository into $OUT: <id>-<version>.zip, the stick NEMESIS.data that installs it,
# and sha256sums.txt. Used by package-ci.yml and package-release.yml.
#
#   PKG         the package repository (checked out)
#   NEMESIS_SRC hmg_nemesis's "NEMESIS Source" (tools/make_nemesis_package.py)
#   OUT         output folder
# Before packaging it runs the repository's own .github/package-build.sh, if it has one, for files that
# are built rather than kept in git. That script gets ANDROID_SDK, BUILD_TOOLS, PLATFORM_JAR, NDK_R27D
# (ci/setup.sh) and, when there is a key, NEMESIS_KEYSTORE / NEMESIS_KEY_ALIAS / NEMESIS_KEY_PASS.
# Then .github/package-test.sh, if there is one, and ci/pkgcheck.py.
set -euo pipefail
TOOLS=$(cd "$(dirname "$0")" && pwd)
: "${PKG:?}" "${NEMESIS_SRC:?}" "${OUT:?}"
export PKG NEMESIS_SRC
mkdir -p "$OUT"

if [ -f "$PKG/.github/package-build.sh" ]; then
    echo "::group::package-build.sh"
    (cd "$PKG" && bash ./.github/package-build.sh)
    echo "::endgroup::"
fi
if [ -f "$PKG/.github/package-test.sh" ]; then
    echo "::group::package-test.sh"
    (cd "$PKG" && bash ./.github/package-test.sh)
    echo "::endgroup::"
fi

python3 "$TOOLS/pkgcheck.py" check "$PKG"
ID=$(python3 "$TOOLS/pkgcheck.py" get "$PKG" id)
VER=$(python3 "$TOOLS/pkgcheck.py" get "$PKG" package-version)
ZIP=$ID-$VER.zip
python3 "$NEMESIS_SRC/tools/make_nemesis_package.py" "$PKG" -o "$OUT/$ZIP"
python3 "$TOOLS/pkgcheck.py" stick "$ZIP" > "$OUT/NEMESIS.data"
# Built files the descriptor names must be in the zip, and nothing from the repository's own dot folders.
python3 - "$PKG" "$OUT/$ZIP" <<'EOF'
import os, sys, zipfile
sys.path.insert(0, os.environ["NEMESIS_SRC"] + "/tools")
from make_nemesis_package import parse_ini
from pathlib import Path
pkg, z = Path(sys.argv[1]), zipfile.ZipFile(sys.argv[2])
names = z.namelist()
kv = parse_ini((pkg / "NEMESIS.data").read_bytes().decode())
miss = []
for (sec, key), val in kv.items():
    if key in ("source", "tool", "pack", "path", "favicon", "preinstall", "postinstall", "preuninstall", "postuninstall") and val:
        v = val.strip('"').rstrip("/")
        if v not in names and not any(n.startswith(v + "/") for n in names):
            miss.append(f"[{sec}] {key}={v}")
dot = [n for n in names if any(p.startswith(".") for p in n.split("/"))]
for m in miss:
    print(f"::error::not in the zip: {m}")
for d in dot:
    print(f"::error::dot path in the zip: {d}")
print(f"{z.filename}: {len(names)} files")
sys.exit(1 if miss or dot else 0)
EOF
(cd "$OUT" && sha256sum -- "$ZIP" NEMESIS.data > sha256sums.txt && cat sha256sums.txt)
if [ -n "${GITHUB_OUTPUT:-}" ]; then
    { echo "id=$ID"; echo "version=$VER"; echo "zip=$ZIP"; } >> "$GITHUB_OUTPUT"
fi
