#!/usr/bin/env python3
"""Deterministic repository-relative link check for README.md and docs/.

Markdown links that look like `](target)` are checked against the repository
tree so a renamed or removed artifact is caught before merge. External URLs,
mailto: links, in-page anchors (`#...`), and autolinks are ignored.

The check is intentionally filesystem-only and does not run the MkDocs build,
so it is fast and deterministic in CI.

Exit codes: 0 = all links resolve, 1 = at least one broken link.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# Matches the target of `[label](target "optional title")`.
LINK_RE = re.compile(r"\]\(([^)]*)\)")

# Targets that are not repository-relative files.
EXTERNAL_SCHEMES = ("http://", "https://", "mailto:", "tel:")
TARGET_EXTENSIONS = {
    ".md",
    ".png",
    ".svg",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".json",
    ".pdf",
    ".csv",
}


def find_docs(roots: list[Path]) -> list[Path]:
    """Collect the Markdown files to check."""
    files: list[Path] = []
    for root in roots:
        if root.is_dir():
            files.extend(sorted(root.rglob("*.md")))
        elif root.is_file() and root.suffix == ".md":
            files.append(root)
    return files


def skip_target(target: str) -> bool:
    """True for links we must not try to resolve against the repo tree."""
    stripped = target.strip()
    if not stripped:
        return True
    if stripped.startswith(EXTERNAL_SCHEMES):
        return True
    if stripped.startswith("#"):  # in-page anchor
        return True
    # No link: a plain `[label](value)` in an HTML/markdown edge case.
    return " " in stripped and not stripped.endswith(('"', "'"))


def resolve_target(doc: Path, target: str) -> Path | None:
    """Resolve a relative markdown target against the file that links to it.

    In-page anchors carry ``...`` after the path (``file.md#section``); strip
    that before resolving. URLs that use a leading '/': are rooted at the
    repository, not the documentation folder.
    """
    t = target.strip()
    if "#" in t:
        t = t.split("#", 1)[0]
    if not t or skip_target(t):
        return None

    candidate = (
        doc.parent.parent / t.lstrip("/") if t.startswith("/") else doc.parent / t
    )

    # Normalize away any ../ or ./ segments for comparison.
    return Path(candidate).resolve()


def check_file(doc: Path, repo_root: Path) -> list[str]:
    """Return a list of broken-target descriptions for one file."""
    problems: list[str] = []
    try:
        text = doc.read_text(encoding="utf-8")
    except OSError as err:
        problems.append(f"{doc!s}: unreadable ({err})")
        return problems

    for match in LINK_RE.finditer(text):
        target = match.group(1).strip()
        if skip_target(target):
            continue
        resolved = resolve_target(doc, target)
        if resolved is None:
            continue
        # Skip anchors / external that slipped through and scheme links.
        resolved_target = target
        if resolved_target.startswith("/"):
            resolved_target = resolved_target.lstrip("/")
        if "#" in resolved_target:
            resolved_target = resolved_target.split("#", 1)[0]
        suffix = Path(resolved_target).suffix
        if suffix and suffix not in TARGET_EXTENSIONS:
            continue
        if not resolved.exists():
            problems.append(f"{doc!s}: broken link target -> {target!r}")

    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("."), help="repository root")
    parser.add_argument(
        "--files",
        nargs="*",
        default=["README.md", "docs/"],
        help="files/directories to check (default: README.md and docs/)",
    )
    args = parser.parse_args(argv)

    repo_root = args.repo.resolve()
    roots = [repo_root / f for f in args.files]
    docs = find_docs(roots)
    if not docs:
        print(f"no markdown files found under {args.files!r}")
        return 0

    problems: list[str] = []
    for doc in docs:
        problems.extend(check_file(doc, repo_root))

    if problems:
        print("Documentation relative-link check FAILED:")
        for p in problems:
            print(f"  {p}")
        return 1

    print(f"Documentation relative-link check passed ({len(docs)} files).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
