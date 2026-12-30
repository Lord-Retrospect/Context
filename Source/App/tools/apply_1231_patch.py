#!/usr/bin/env python3
"""Apply the staged, XZ-compressed Context 1.2.3.1 source patch safely.

The patch is stored as consecutive Python base85-encoded segments under
.github/patches. This script validates every target path, checks applicability,
and is idempotent so the same CI workflows can run against the resulting commit.
"""
from __future__ import annotations

import base64
import lzma
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PATCH_DIR = ROOT / ".github" / "patches"
SEGMENTS = sorted(PATCH_DIR.glob("context1231-*.b85"))
ALLOWED_PREFIXES = ("Source/App/", "Docs/")


def git_apply(args: list[str], patch: bytes) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["git", "apply", *args, "-"],
        cwd=ROOT,
        input=patch,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def main() -> int:
    if len(SEGMENTS) < 1:
        raise SystemExit("No Context 1.2.3.1 patch segments were found.")
    try:
        encoded = "".join(path.read_text(encoding="ascii").strip() for path in SEGMENTS)
        compressed = base64.b85decode(encoded.encode("ascii"))
        decoder = lzma.LZMADecompressor()
        patch = decoder.decompress(compressed)
        patch_text = patch.decode("utf-8")
        print(f"Patch diagnostics: compressed={len(compressed)} bytes; decoded={len(patch)} bytes; xz_eof={decoder.eof}.")
        print("Patch head: " + repr(patch_text[:240]))
        print("Patch tail: " + repr(patch_text[-160:]))
        print("Compressed tail: " + compressed[-24:].hex())
        print("Patch paths: " + ", ".join(re.findall(r"(?m)^diff --git a/(.*?) b/(.*?)$", patch_text)[:0]))
        if not decoder.eof:
            paths_preview = re.findall(r"(?m)^diff --git a/(.*?) b/(.*?)$", patch_text)
            print("Decoded diff paths: " + ", ".join(dict.fromkeys(b for _, b in paths_preview)))
            raise SystemExit("Staged XZ patch stream is incomplete; refusing to apply until the payload is verified.")
    except Exception as exc:
        raise SystemExit(f"Could not decode the staged 1.2.3.1 patch: {exc}") from exc

    if not patch_text.startswith("diff --git "):
        raise SystemExit("Decoded payload is not a Git unified patch; refusing to apply it.")

    paths: list[str] = []
    for line in patch_text.splitlines():
        match = re.match(r"^diff --git a/(.*?) b/(.*?)$", line)
        if not match:
            continue
        old_path, new_path = match.groups()
        for path in (old_path, new_path):
            if path == "/dev/null":
                continue
            if not path.startswith(ALLOWED_PREFIXES):
                raise SystemExit(f"Patch target outside approved source/docs scope: {path}")
            if path not in paths:
                paths.append(path)

    if not paths:
        raise SystemExit("The decoded patch contains no approved source or documentation paths.")

    check = git_apply(["--check", "--whitespace=nowarn"], patch)
    if check.returncode == 0:
        applied = git_apply(["--whitespace=nowarn"], patch)
        if applied.returncode != 0:
            raise SystemExit(applied.stderr.decode("utf-8", "replace"))
        print(f"Applied Context 1.2.3.1 patch: {len(paths)} paths, {len(patch)} bytes.")
        changed_paths = paths
    else:
        reverse = git_apply(["--reverse", "--check", "--whitespace=nowarn"], patch)
        if reverse.returncode == 0:
            print("Context 1.2.3.1 source patch is already applied; no changes made.")
            changed_paths = []
        else:
            detail = check.stderr.decode("utf-8", "replace")
            reverse_detail = reverse.stderr.decode("utf-8", "replace")
            raise SystemExit(
                "Patch neither applies cleanly nor matches an already-applied state.\n"
                f"Forward check:\n{detail}\nReverse check:\n{reverse_detail}"
            )

    version_file = ROOT / "Source" / "App" / "VERSION.txt"
    if not version_file.exists() or version_file.read_text(encoding="utf-8").strip() != "1.2.3.1":
        raise SystemExit("Source/App/VERSION.txt does not identify this candidate as 1.2.3.1.")

    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as stream:
            stream.write("changed_paths=" + " ".join(changed_paths) + "\n")
    print("Patch paths: " + ", ".join(paths))
    return 0


if __name__ == "__main__":
    sys.exit(main())
