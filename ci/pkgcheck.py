#!/usr/bin/env python3
"""Checks and release facts for one NEMESIS package repository (used by .github/workflows/package-*.yml).

  pkgcheck.py check PKG_DIR          descriptor (NEMESIS's own validate()), every file it names is there,
                                      head-unit scripts parse under mksh and call only commands the unit has
  pkgcheck.py get PKG_DIR KEY        a [nemesis] value (id, package-version, name, changelog, ...); PKG_DIR may
                                      also be a NEMESIS.data file
  pkgcheck.py descriptor-diff OLD NEW  descriptor keys that differ, other than the wording and package-version
                                      (printed; exit 0 either way, non-zero only if a file can't be read)
  pkgcheck.py notes PKG_DIR ZIP      release notes for the zip
  pkgcheck.py stick ZIP              the NEMESIS.data that installs ZIP from a USB stick root

NEMESIS_SRC must point at hmg_nemesis's "NEMESIS Source" (for tools/make_nemesis_package.py and the unit's
command rules in tests/pkg_livepatch_check.py).
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SRC = Path(os.environ.get("NEMESIS_SRC", "")).resolve()
if not (SRC / "tools" / "make_nemesis_package.py").is_file():
    sys.exit(f"NEMESIS_SRC={SRC} is not hmg_nemesis's 'NEMESIS Source'")
sys.path.insert(0, str(SRC / "tools"))
sys.path.insert(0, str(SRC / "tests"))
from make_nemesis_package import parse_ini, validate  # noqa: E402
from pkg_livepatch_check import CMD  # noqa: E402  (commands the unit's shell does not have)

# Descriptor keys whose value is a file or folder inside the package.
PATH_KEYS = ("source", "tool", "pack", "path", "favicon", "preinstall", "postinstall", "preuninstall", "postuninstall")
SCRIPT_DIRS = ("scripts", "svc", "bin")
MV_OPT = re.compile(r"(?:^|[;&|(]|\bthen|\bdo|\belse|\$\()\s*mv\s+-[a-z]", re.M)
COMMENT = re.compile(r"(^|\s)#.*$")
SHELL = shutil.which("mksh") or shutil.which("bash")


def meta(pkg: Path) -> dict[tuple[str, str], str]:
    f = pkg if pkg.is_file() else pkg / "NEMESIS.data"
    return parse_ini(f.read_bytes().decode("utf-8"))


# Descriptor keys that only describe the package; any other change changes what installs.
WORDING = {"name", "short-desc", "detailed-desc", "changelog", "package-version"}


def descriptor_diff(old: Path, new: Path) -> list[str]:
    a, b = meta(old), meta(new)
    return sorted(f"[{s}] {k}" for (s, k) in set(a) | set(b)
                  if not (s == "nemesis" and k in WORDING) and a.get((s, k)) != b.get((s, k)))


def get(pkg: Path, key: str) -> str:
    return meta(pkg).get(("nemesis", key), "")


def strip(text: str) -> str:
    """Comments and quoted-heredoc bodies are not commands."""
    out, end = [], None
    for line in text.splitlines():
        if end is not None:
            if line == end:
                end = None
            out.append("")
            continue
        m = re.search(r"<<-?\s*'([A-Za-z_0-9]+)'", line)
        if m:
            end = m.group(1)
        out.append(COMMENT.sub(r"\1", line))
    return "\n".join(out)


def shell_scripts(pkg: Path, named: set[str]) -> list[Path]:
    out = set()
    for d in SCRIPT_DIRS:
        for p in (pkg / d).rglob("*") if (pkg / d).is_dir() else []:
            if p.is_file():
                head = p.read_bytes()[:64]
                if head.startswith(b"#!") and b"sh" in head.split(b"\n")[0]:
                    out.add(p)
    for n in named:
        p = pkg / n
        if p.is_file() and p.suffix == ".sh":
            out.add(p)
    return sorted(out)


def check(pkg: Path) -> int:
    bad: list[str] = []
    for w in validate(pkg / "NEMESIS.data"):  # exits on what the unit would refuse
        print(f"::warning file=NEMESIS.data::{w}")
    kv = meta(pkg)
    named = set()
    for (sec, key), val in kv.items():
        if key not in PATH_KEYS or not val:
            continue
        rel = val.strip().strip('"')
        if rel.startswith("/") or ".." in Path(rel).parts:
            bad.append(f"[{sec}] {key}={rel} is not a path inside the package")
            continue
        named.add(rel)
        if not (pkg / rel).exists():
            bad.append(f"[{sec}] {key}={rel} is missing (build it first, or it is not in git)")
    scripts = shell_scripts(pkg, named)
    for p in scripts:
        rel = p.relative_to(pkg)
        body = strip(p.read_text(encoding="utf-8", errors="replace"))
        for m in CMD.finditer(body):
            bad.append(f"{rel}:{body.count(chr(10), 0, m.start()) + 1}: calls `{m.group(1)}`, which the unit does not have")
        for m in MV_OPT.finditer(body):
            bad.append(f"{rel}:{body.count(chr(10), 0, m.start()) + 1}: mv with an option (the unit's mv takes none)")
        r = subprocess.run([SHELL, "-n", str(p)], capture_output=True, text=True)
        if r.returncode:
            bad.append(f"{rel}: does not parse under {os.path.basename(SHELL)}: {r.stderr.strip()}")
    for b in bad:
        print(f"::error::{b}")
    print(f"{kv.get(('nemesis', 'id'))} {kv.get(('nemesis', 'package-version'))}: {len(named)} descriptor paths, "
          f"{len(scripts)} head-unit scripts ({os.path.basename(SHELL)}), {len(bad)} problem(s)")
    return 1 if bad else 0


def notes(pkg: Path, zip_name: str) -> str:
    kv = meta(pkg)
    g = lambda k: kv.get(("nemesis", k), "").strip()  # noqa: E731
    deps = [d.strip() for d in g("depends").split(",") if d.strip()]
    needs = [d for d in deps if not d.startswith("!")]
    refuses = [d[1:] for d in deps if d.startswith("!")]
    lines = [f"**{g('name') or g('id')} {g('package-version')}**" + (f": {g('changelog')}" if g("changelog") else ""), ""]
    if g("detailed-desc"):
        lines += [g("detailed-desc"), ""]
    elif g("short-desc"):
        lines += [g("short-desc"), ""]
    if needs:
        lines.append("Needs: " + ", ".join(f"`{d}`" for d in needs))
    if refuses:
        lines.append("Not with: " + ", ".join(f"`{d}`" for d in refuses))
    lines += [
        "",
        "## Install",
        "",
        "- From the Package Store in the NEMESIS Manager, or",
        f"- from a USB stick: copy `{zip_name}` and `NEMESIS.data` to the stick's root and insert it.",
        "",
        "`sha256sums.txt` has the SHA-256 of both files.",
    ]
    return "\n".join(lines) + "\n"


def main(a: list[str]) -> None:
    if a[:1] == ["check"] and len(a) == 2:
        sys.exit(check(Path(a[1])))
    elif a[:1] == ["get"] and len(a) == 3:
        print(get(Path(a[1]), a[2]))
    elif a[:1] == ["descriptor-diff"] and len(a) == 3:
        d = descriptor_diff(Path(a[1]), Path(a[2]))
        if d:
            print("\n".join(d))
    elif a[:1] == ["notes"] and len(a) == 3:
        print(notes(Path(a[1]), a[2]), end="")
    elif a[:1] == ["stick"] and len(a) == 2:
        print(f"[nemesis]\nversion=1.0\ntype=install\npath={a[1]}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
