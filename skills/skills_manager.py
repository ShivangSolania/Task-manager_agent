from __future__ import annotations

from pathlib import Path
from typing import TypedDict


SKILLS_DIR = Path(__file__).parent
SKILL_FILE_NAME = "skill.md"


class SkillMatch(TypedDict):
    name: str
    content: str


def _read_existing_skills() -> dict[str, str]:
    skills: dict[str, str] = {}
    for path in sorted(SKILLS_DIR.glob(f"*/{SKILL_FILE_NAME}")):
        skills[path.parent.name] = path.read_text(encoding="utf-8")
    return skills


def load_skill_guidance() -> str:
    skills = _read_existing_skills()
    return "\n\n".join(f"## Skill: {name}\n{content.strip()}" for name, content in skills.items())


def _score(user_goal: str, name: str, content: str) -> int:
    haystack = f"{name} {content}".lower()
    words = {word for word in user_goal.lower().replace("_", " ").split() if len(word) > 2}
    return sum(1 for word in words if word in haystack)


def search_skills(user_goal: str, limit: int = 3) -> list[SkillMatch]:
    skills = _read_existing_skills()
    scored = [
        (name, content, _score(user_goal, name, content))
        for name, content in skills.items()
    ]
    matches = [
        {"name": name, "content": content.strip()}
        for name, content, score in sorted(scored, key=lambda item: item[2], reverse=True)
        if score > 0
    ]
    return matches[:limit]
