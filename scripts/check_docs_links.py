"""Check that relative Markdown links in the repository point to files that exist.

Usage: python scripts/check_docs_links.py [root]
Exit code 0 when every relative link resolves, 1 otherwise.
External (http/https/mailto) links and pure #anchors are ignored.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
SKIP_DIRS = {".git", ".venv", "node_modules", ".mypy_cache", ".ruff_cache", ".pytest_cache"}


def iter_markdown(root: Path) -> list[Path]:
    return [
        p
        for p in root.rglob("*.md")
        if not any(part in SKIP_DIRS for part in p.relative_to(root).parts)
    ]


def broken_links(md_file: Path, root: Path) -> list[str]:
    problems: list[str] = []
    text = md_file.read_text(encoding="utf-8")
    in_fence = False
    for lineno, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for target in LINK_RE.findall(line):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path_part = target.split("#", 1)[0]
            if not path_part:
                continue
            resolved = (md_file.parent / path_part).resolve()
            if not resolved.exists():
                problems.append(f"{md_file.relative_to(root)}:{lineno}: broken link -> {target}")
    return problems


def main(argv: list[str]) -> int:
    root = Path(argv[1]).resolve() if len(argv) > 1 else Path.cwd()
    problems: list[str] = []
    for md_file in iter_markdown(root):
        problems.extend(broken_links(md_file, root))
    for problem in problems:
        print(problem)
    print(f"checked {len(iter_markdown(root))} markdown files, {len(problems)} broken link(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
