"""Check the Claude Code / Codex plugin files (.claude-plugin/, skills/, commands/).

`claude plugin validate .` is the full check; this one needs no extra tools.
"""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_SKILLS = {"stxscript-write", "stxscript-review"}


def load(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    assert m, f"{path}: no YAML frontmatter"
    fields = {}
    for line in m.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep and not line.startswith(" "):
            fields[key.strip()] = value.strip()
    return fields, m.group(2)


def test_manifests_agree():
    plugin = load(".claude-plugin/plugin.json")
    market = load(".claude-plugin/marketplace.json")
    assert re.fullmatch(r"[a-z0-9][a-z0-9-]*", plugin["name"])
    assert plugin["author"] == {"name": "Cryptuon"}
    for field in ("name", "owner", "plugins"):
        assert field in market
    entries = [p for p in market["plugins"] if p["name"] == plugin["name"]]
    assert len(entries) == 1
    assert entries[0]["source"] in ("./", ".")


def test_plugin_version_matches_package():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    version = re.search(r'^version = "([^"]+)"', pyproject, re.M).group(1)
    assert load(".claude-plugin/plugin.json")["version"] == version


def test_no_mcp_config():
    # StxScript has no MCP server; do not ship an .mcp.json that points at one.
    assert not (ROOT / ".mcp.json").exists()


@pytest.mark.parametrize("skill", sorted(EXPECTED_SKILLS))
def test_skill(skill):
    fields, body = frontmatter(ROOT / "skills" / skill / "SKILL.md")
    assert fields.get("name") == skill
    assert fields.get("description")
    assert body.strip()


def test_no_unexpected_skills():
    found = {p.name for p in (ROOT / "skills").iterdir() if p.is_dir()}
    assert found == EXPECTED_SKILLS


@pytest.mark.parametrize(
    "command", sorted(p.name for p in (ROOT / "commands").glob("*.md"))
)
def test_command(command):
    fields, body = frontmatter(ROOT / "commands" / command)
    assert fields.get("description")
    assert body.strip()
