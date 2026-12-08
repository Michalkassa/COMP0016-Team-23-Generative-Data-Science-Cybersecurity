"""Checks the skill files: frontmatter, and that chart kinds match their files."""

import re
from pathlib import Path

import pytest
from runner import BASE_DIR, load_role, split_frontmatter

SKILLS_DIR = BASE_DIR / "skills"
CHART_TYPES_DIR = SKILLS_DIR / "charts" / "types"
TYPE_SECTIONS = ["Use when", "Data", "Draw", "Read it as", "Mistakes to avoid", "Caveat"]


def skill_dirs() -> list[Path]:
    return sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir() and not p.name.startswith("_"))


def chart_type_files() -> list[Path]:
    return sorted(p for p in CHART_TYPES_DIR.glob("*.md") if not p.stem.startswith("_"))


def read(path: Path) -> tuple[dict, str]:
    return split_frontmatter(path.read_text(encoding="utf-8"))


def test_skill_template_frontmatter_parses():
    meta, _ = read(SKILLS_DIR / "_TEMPLATE" / "SKILL.md")
    assert set(meta) == {"name", "description"}


@pytest.mark.parametrize("folder", skill_dirs(), ids=lambda p: p.name)
def test_skill_frontmatter(folder):
    meta, body = read(folder / "SKILL.md")

    assert meta["name"] == folder.name
    assert isinstance(meta["description"], str) and meta["description"].strip()
    assert body.startswith("# ")


def test_charts_skill_is_used_by_the_interpreter():
    assert "charts" in load_role("interpreter").skills


def test_chart_kind_table_matches_type_files():
    _, body = read(SKILLS_DIR / "charts" / "SKILL.md")
    rows = re.findall(r"^\| `([a-z-]+)` \| `types/([a-z-]+)\.md` \|", body, flags=re.MULTILINE)

    assert rows, "the kinds table in charts/SKILL.md is missing"
    assert all(kind == stem for kind, stem in rows)
    assert sorted(kind for kind, _ in rows) == [p.stem for p in chart_type_files()]


@pytest.mark.parametrize("path", chart_type_files(), ids=lambda p: p.stem)
def test_chart_type_file(path):
    meta, body = read(path)

    assert meta["kind"] == path.stem
    assert isinstance(meta["description"], str) and meta["description"].strip()
    assert re.findall(r"^## (.+)$", body, flags=re.MULTILINE) == TYPE_SECTIONS
    assert f'make_chart(kind="{path.stem}"' in body
