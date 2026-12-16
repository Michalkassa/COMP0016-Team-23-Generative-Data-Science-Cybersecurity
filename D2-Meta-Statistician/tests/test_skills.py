"""Checks the skill files: frontmatter, sections, tool names, and chart kinds vs their files."""

import re
from pathlib import Path

import pytest
from runner import SKILLS_DIR, available_roles, load_role, split_frontmatter

CHART_TYPES_DIR = SKILLS_DIR / "charts" / "types"
TYPE_SECTIONS = ["Use when", "Data", "Draw", "Read it as", "Mistakes to avoid", "Caveat"]
# The ## sections of skills/_TEMPLATE/SKILL.md, in order.
SKILL_SECTIONS = ["Inputs", "Steps", "Rules", "Output", "Checks", "Example"]
# Skills written from the current template (charts predates the Rules section).
TEMPLATE_SKILLS = [
    "dag-leakage",
    "data-checks",
    "explain-results",
    "objective-plan",
    "run-experiment",
    "statistics-review",
]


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


def test_skill_template_sections_in_order():
    _, body = read(SKILLS_DIR / "_TEMPLATE" / "SKILL.md")
    assert re.findall(r"^## (.+)$", body, flags=re.MULTILINE) == SKILL_SECTIONS


@pytest.mark.parametrize("role", available_roles())
def test_every_listed_skill_exists(role):
    missing = [s for s in load_role(role).skills if not (SKILLS_DIR / s / "SKILL.md").is_file()]
    assert missing == []


@pytest.mark.parametrize("name", TEMPLATE_SKILLS)
def test_skill_has_the_six_sections_in_order(name):
    _, body = read(SKILLS_DIR / name / "SKILL.md")
    assert re.findall(r"^## (.+)$", body, flags=re.MULTILINE) == SKILL_SECTIONS


@pytest.mark.parametrize("folder", skill_dirs(), ids=lambda p: p.name)
def test_skill_names_only_tools_of_the_roles_that_use_it(folder):
    roles = [load_role(r) for r in available_roles()]
    all_tools = {tool for r in roles for tool in r.tools}
    allowed = {tool for r in roles if folder.name in r.skills for tool in r.tools}
    _, body = read(folder / "SKILL.md")

    named = set(re.findall(r"`([a-z_]+)", body)) & all_tools
    assert named - allowed == set(), f"{folder.name} names tools its roles do not have"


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
