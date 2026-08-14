"""Tests for the deterministic documentation relative-link checker.

These are self-contained and do not import the civicdecision package, so they
can run in the docs workflow with only the Python standard library.
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "check_doc_links.py"


def run_check(repo: Path, files: list[str]) -> tuple[int, str]:
    """Run the checker as a subprocess and return (exit_code, output)."""
    import subprocess

    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--repo", str(repo), "--files", *files],
        capture_output=True,
        text=True,
    )
    return result.returncode, (result.stdout + result.stderr)


def test_valid_and_missing_links(tmp_path: Path) -> None:
    """A valid relative link passes; a missing target fails with a clear path."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "good.md").write_text("# Good\n", encoding="utf-8")
    (tmp_path / "docs" / "index.md").write_text(
        "See [good](good.md) and [bad](missing.md)\n", encoding="utf-8"
    )

    code, out = run_check(tmp_path, ["docs/"])
    assert code == 1, out
    assert "index.md" in out
    assert "missing.md" in out


def test_all_valid_links_pass(tmp_path: Path) -> None:
    """Every relative link resolving passes with a clear success message."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "good.md").write_text("# Good\n", encoding="utf-8")
    (tmp_path / "docs" / "index.md").write_text(
        "See [good](good.md)\n", encoding="utf-8"
    )

    code, out = run_check(tmp_path, ["docs/"])
    assert code == 0, out
    assert "passed" in out


def test_external_urls_and_anchors_are_ignored(tmp_path: Path) -> None:
    """External URLs and in-page anchors must not be treated as file targets."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "index.md").write_text(
        "[site](https://example.com/x)\n"
        "[mail](mailto:a@b.c)\n"
        "[anchor](#section)\n",
        encoding="utf-8",
    )

    code, out = run_check(tmp_path, ["docs/"])
    assert code == 0, out


def test_subdirectory_and_nested_links_resolve(tmp_path: Path) -> None:
    """Links to files in subdirectories resolve relative to the linking file."""
    (tmp_path / "docs" / "sub").mkdir(parents=True)
    (tmp_path / "docs" / "sub" / "nested.md").write_text("# Nested\n", encoding="utf-8")
    (tmp_path / "docs" / "index.md").write_text(
        "See [nested](sub/nested.md)\n", encoding="utf-8"
    )

    code, out = run_check(tmp_path, ["docs/"])
    assert code == 0, out
