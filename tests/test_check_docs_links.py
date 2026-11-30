from pathlib import Path

from scripts.check_docs_links import broken_links, main


def test_valid_relative_link_passes(tmp_path: Path) -> None:
    (tmp_path / "b.md").write_text("# b\n", encoding="utf-8")
    a = tmp_path / "a.md"
    a.write_text("see [b](b.md) and [section](b.md#x)\n", encoding="utf-8")
    assert broken_links(a, tmp_path) == []


def test_missing_target_is_reported(tmp_path: Path) -> None:
    a = tmp_path / "a.md"
    a.write_text("see [gone](nope.md)\n", encoding="utf-8")
    problems = broken_links(a, tmp_path)
    assert len(problems) == 1
    assert "nope.md" in problems[0]


def test_external_anchor_and_code_fence_links_ignored(tmp_path: Path) -> None:
    a = tmp_path / "a.md"
    a.write_text(
        "[web](https://example.com) [here](#top)\n```\n[x](missing.md)\n```\n",
        encoding="utf-8",
    )
    assert broken_links(a, tmp_path) == []


def test_main_exit_codes(tmp_path: Path) -> None:
    (tmp_path / "ok.md").write_text("[self](ok.md)\n", encoding="utf-8")
    assert main(["x", str(tmp_path)]) == 0
    (tmp_path / "bad.md").write_text("[no](missing.md)\n", encoding="utf-8")
    assert main(["x", str(tmp_path)]) == 1
