from __future__ import annotations

from pathlib import Path

from myassistant.skill_loader import load_domain_skill


def test_load_domain_skill_reads_skill_file(tmp_path: Path):
    skill_dir = tmp_path / "skills" / "gmail"
    skill_dir.mkdir(parents=True)
    skill_file = skill_dir / "SKILL.md"
    skill_file.write_text(
        "---\nname: gmail\ndescription: Gmail skill\n---\n\n# Gmail Skill\n",
        encoding="utf-8",
    )

    skill = load_domain_skill("gmail", root=tmp_path)

    assert skill is not None
    assert skill.name == "gmail"
    assert skill.path == skill_file
    assert "Gmail Skill" in skill.content


def test_load_domain_skill_returns_none_when_missing(tmp_path: Path):
    assert load_domain_skill("gmail", root=tmp_path) is None
