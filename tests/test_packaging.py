import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MCP_URL = "https://api.voygr.tech/places/mcp"
DISPLAY_NAME = "VOYGR: Local Business Leads"
# The folder submitted to the Claude plugin directory.
PLUGIN = ROOT / "plugins/local-business-leads"
SKILL = PLUGIN / "skills/local-business-leads/SKILL.md"
# The prospecting plugin skill at v0.2.6, which this plugin's workflow copies.
SOURCE_SKILL = ROOT / "tests/fixtures/prospecting-0.2.6-SKILL.md"
ALLOWED_SUFFIXES = {".md", ".json", ".png"}
REFUSED_NAMES = {"claude.md", "claude.local.md", "agents.md"}
TEXT_SUFFIXES = {".md", ".json"}


def section(text, heading):
    """Return the body of a `## ` section, up to the next `## ` heading."""
    text = text.replace("\r\n", "\n")
    assert heading + "\n" in text, f"missing section {heading!r}"
    body = text.split(heading + "\n", 1)[1]
    match = re.search(r"^## ", body, re.MULTILINE)
    return body[:match.start()] if match else body


def manifest():
    return json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text())


class TestPluginPackaging(unittest.TestCase):
    def test_plugin_has_only_allowed_files(self):
        files = [p for p in PLUGIN.rglob("*") if p.is_file()]
        self.assertTrue(files)
        for path in files:
            with self.subTest(path=str(path.relative_to(PLUGIN))):
                self.assertIn(path.suffix.lower(), ALLOWED_SUFFIXES)
                self.assertNotIn(path.name.lower(), REFUSED_NAMES)

    def test_plugin_reads_no_local_credentials(self):
        # The directory refuses plugins that read keys from the user's machine;
        # this plugin authenticates through MCP browser sign-in only.
        pattern = re.compile(r"VOYGR_API_KEY|PLACECALL_API_KEY|X-API-Key|\$[A-Z_]{3,}|\bexport\s+[A-Z_]+=")
        for path in PLUGIN.rglob("*"):
            if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES:
                with self.subTest(path=str(path.relative_to(PLUGIN))):
                    self.assertIsNone(pattern.search(path.read_text()))

    def test_plugin_text_has_no_commands_or_web_addresses(self):
        # The directory refuses commands, install steps and web addresses in
        # plugin text. Web addresses may stay in the plugin README and in link
        # fields of plugin.json; install steps and commands may not.
        address = re.compile(r"https?://|www\.|\b[\w.-]+@[\w-]+\.\w+|\b[\w-]+\.(?:tech|com|dev|io|net|org)\b")
        command = re.compile(r"(?<![\w`])/(?:mcp|plugin)\b|\binstall|\bdownload|\bnpm\b|\bcurl\b|\$[A-Z_]{2,}|\.json\b|```", re.IGNORECASE)
        skill = SKILL.read_text()
        readme = (PLUGIN / "README.md").read_text()
        with self.subTest(file="SKILL.md"):
            self.assertIsNone(address.search(skill))
            self.assertIsNone(command.search(skill))
        with self.subTest(file="README.md"):
            self.assertIsNone(command.search(readme))
        with self.subTest(file="plugin.json description"):
            self.assertIsNone(address.search(manifest()["description"]))
            self.assertIsNone(command.search(manifest()["description"]))

    def test_readme_states_data_and_model_disclosures(self):
        # The directory refuses listings that return named people's contacts
        # without sources, legal basis and opt-out, or that do not say which
        # other AI model writes the answers.
        readme = (PLUGIN / "README.md").read_text()
        for item in ("publicly available sources", "legitimate interest",
                     "support@voygr.tech", "privacy-policy", "third-party AI models",
                     "currently run by"):
            with self.subTest(item=item):
                self.assertIn(item, readme)

    def test_mcp_server_is_places(self):
        self.assertEqual(manifest()["mcpServers"],
                         {"places": {"type": "http", "url": MCP_URL}})

    def test_names(self):
        self.assertEqual(manifest()["name"], "local-business-leads")
        self.assertRegex(SKILL.read_text(), r"(?m)^name: local-business-leads$")
        self.assertEqual((PLUGIN / "README.md").read_text().splitlines()[0],
                         f"# {DISPLAY_NAME}")
        self.assertIn(f"# {DISPLAY_NAME}\n", SKILL.read_text())

    def test_no_old_plugin_name(self):
        m = manifest()
        self.assertNotIn("prospecting", m["name"])
        for path in m["skills"]:
            self.assertNotIn("prospecting", path)
        self.assertNotIn("VOYGR Prospecting", SKILL.read_text())
        self.assertNotIn("VOYGR Prospecting", (PLUGIN / "README.md").read_text())

    def test_description_leads_with_brand_terms(self):
        description = manifest()["description"]
        self.assertTrue(description.startswith("Find US local businesses"))
        for word in ("owner", "email", "phone"):
            with self.subTest(word=word):
                self.assertIn(word, description)

    def test_link_fields_point_at_this_repo(self):
        m = manifest()
        repo = "https://github.com/voygr-tech/local-business-leads"
        self.assertEqual(m["homepage"], repo)
        self.assertEqual(m["repository"], repo)
        self.assertEqual(m["author"], {"name": "VOYGR", "url": "https://voygr.tech"})
        self.assertEqual(m["license"], "MIT")

    def test_icon_exists(self):
        icon = PLUGIN / manifest()["icon"]
        self.assertTrue(icon.is_file())
        self.assertEqual(icon.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

    def test_skill_workflow_matches_prospecting_snapshot(self):
        plugin = SKILL.read_text()
        source = SOURCE_SKILL.read_text()
        self.assertEqual(section(plugin, "## Sign in"),
                         section(source, "## Sign in").replace("VOYGR Prospecting", "VOYGR places"))
        for heading in ("## Workflow", "## Qualified prospect shortlist",
                        "## Presenting results", "## Limits"):
            with self.subTest(section=heading):
                self.assertEqual(section(plugin, heading), section(source, heading))
        self.assertRegex(plugin, r"(?m)^description: Use when finding US local businesses")


    def test_no_generated_files_tracked(self):
        import subprocess
        tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True,
                                 text=True, check=True).stdout.splitlines()
        self.assertEqual([f for f in tracked if "__pycache__" in f or f.endswith(".pyc")], [])

    def test_marketplace_points_to_plugin(self):
        marketplace = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual(marketplace["name"], "voygr")
        entry = marketplace["plugins"][0]
        self.assertEqual(entry["source"], "./plugins/local-business-leads")
        self.assertEqual(entry["name"], manifest()["name"])
        self.assertEqual(entry["displayName"], DISPLAY_NAME)
        self.assertTrue((ROOT / entry["source"]).is_dir())

    def test_versions_match(self):
        marketplace = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        skill_version = re.search(r'(?m)^  version: "([^"]+)"$', SKILL.read_text()).group(1)
        self.assertEqual({manifest()["version"], marketplace["plugins"][0]["version"],
                          skill_version}, {"0.3.0"})


if __name__ == "__main__":
    unittest.main()
