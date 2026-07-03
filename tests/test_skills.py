"""
Network-free validation of the Claude Code skills in .claude/skills/.

Checks each SKILL.md against the authoring rules from the official docs
(docs/SKILLS_PLAN.md §2): valid frontmatter, a third-person description
within the length cap, a legal skill name, and a concise body.
PyYAML is used when available but is not required.
"""
import re
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover - optional dependency
    yaml = None

_REPO = Path(__file__).resolve().parent.parent
SKILL_DIRS = [_REPO / ".claude" / "skills", _REPO / "personal-skills"]
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
# First-/second-person openings break skill discovery per the authoring docs.
BAD_DESCRIPTION_START = re.compile(r"^(i|you|we)\b", re.IGNORECASE)

EXPECTED_SKILLS = {
    "tdd-cycle",
    "debugging",
    "summarize-changes",
    "commit",
    "oss-contribution",
    "handoff",
}


def _skill_files():
    return sorted(f for d in SKILL_DIRS for f in d.glob("*/SKILL.md"))


def _split(text):
    """Return (frontmatter_lines, body_lines) of a SKILL.md."""
    lines = text.splitlines()
    assert lines and lines[0] == "---", "SKILL.md must start with '---'"
    end = lines[1:].index("---") + 1
    return lines[1:end], lines[end + 1:]


def _frontmatter_dict(fm_lines):
    if yaml is not None:
        data = yaml.safe_load("\n".join(fm_lines))
        assert isinstance(data, dict)
        return {k: str(v) for k, v in data.items()}
    data = {}
    for line in fm_lines:
        if line.strip() and not line.startswith((" ", "\t", "-")):
            key, _, value = line.partition(":")
            data[key.strip()] = value.strip()
    return data


def test_expected_skills_present():
    for base in SKILL_DIRS:
        found = {p.parent.name for p in base.glob("*/SKILL.md")}
        assert EXPECTED_SKILLS <= found, (
            f"{base.name}: missing skills: {EXPECTED_SKILLS - found}"
        )


def test_skill_names_are_legal():
    for path in _skill_files():
        assert NAME_RE.match(path.parent.name), path.parent.name


def test_frontmatter_and_description():
    for path in _skill_files():
        fm_lines, _ = _split(path.read_text(encoding="utf-8"))
        data = _frontmatter_dict(fm_lines)
        desc = data.get("description", "")
        assert desc, f"{path}: missing description"
        assert len(desc) <= 1024, f"{path}: description over 1024 chars"
        assert not BAD_DESCRIPTION_START.match(desc), (
            f"{path}: description must be third person"
        )
        if "name" in data:
            assert data["name"] == path.parent.name, (
                f"{path}: frontmatter name must match directory"
            )


def test_body_is_concise():
    for path in _skill_files():
        _, body = _split(path.read_text(encoding="utf-8"))
        assert len(body) <= 500, f"{path}: body over 500 lines"
