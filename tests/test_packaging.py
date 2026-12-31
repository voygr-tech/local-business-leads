import json
import re
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
MCP_URL = "https://api.voygr.tech/places/mcp"
DISPLAY_NAME = "VOYGR: Local Business Leads"
# The description Claude's plugin page shows (it shows only plugin.json's
# description). Yarik asked for a very detailed one (VOYG-1438 01a29cae);
# Eng Lead approved it with the legal basis sentence (01a29cb3). Anthropic's
# plugin docs set no length limit on description.
DIRECTORY_TAGLINE = "Find local business leads anywhere in the US, from 16M+ places, with owner names, business emails and phone numbers where VOYGR finds them, plus websites, opening hours and open or closed status. Describe who you sell to, such as dentists in Austin, roofing contractors in the Dallas metro area or cafes within a mile of an address, and Claude counts the matches for free, then builds the list. Qualify every lead with the details you sell on: the booking or POS system each business runs (OpenTable, Resy, Toast, Square, Mindbody), delivery apps, seating capacity, private event space, catering, or any question you write in plain English. Build a shortlist, add more businesses to it later, and export a CSV for your CRM or email tool, or open the list in the VOYGR app. Every paid step shows VOYGR's credit quote first and spends nothing until you say yes, and you can lower your daily credit limit from Claude at any time. The plugin works only with VOYGR's own US results, never guesses missing contacts, and never sends email or messages for you. Owner and key-people details are business contact information that VOYGR collects from public business websites and registries, calls to the business and, where applicable, data providers. VOYGR relies on its legitimate interest in providing business-to-business prospecting services and holds only professional details. Anyone listed can ask VOYGR to be removed. Sign in with your VOYGR account in the browser; no API key needed."
# The folder submitted to the Claude plugin directory.
PLUGIN = ROOT / "plugins/local-business-leads"
SKILL = PLUGIN / "skills/local-business-leads/SKILL.md"
# The prospecting plugin skill at v0.2.6, which this plugin's workflow copies.
# Stored as .txt so skill crawlers do not list it as a skill named "prospecting".
SOURCE_SKILL = ROOT / "tests/fixtures/prospecting-0.2.6-SKILL.md.txt"
SKILL_DIR = SKILL.parent
# ClawHub reads the skill's icon from this file (openclaw/clawhub skillPresentation.ts).
OPENAI_YAML = SKILL_DIR / "agents/openai.yaml"
SHORT_DESCRIPTION = "Find local leads with owners"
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


# The workflow and shortlist are the 0.2.6 snapshot's, except where every paid
# action now asks once, on a price from the free tools, before the first paid
# call (ZBVO-452; Eng Lead, VOYG-1438 01a2952e and 01a297c8; poi_enrichment#1897,
# Eng Lead, VOYG-1515 01a2b36f), and where the user hears that an upload goes to
# VOYGR and answers first (Eng Lead, VOYG-1438 01a2b69a and 01a2b6a7). The agreed
# price goes in the paid call itself, and nothing promises a free look at the
# places (Eng Lead, VOYG-1515 01a2c001 and 01a2c126).
WORKFLOW_CHANGES_SINCE_SNAPSHOT = [
    (('2. Before `places_find`, tell the user how many places you will import and\n'
     '   that each imported place costs credits. Get their approval before calling\n'
     "   the tool. The MCP server can run an action under the account's confirmation\n"
     '   limit immediately, so do not rely on it to ask first. Use `places_find` to\n'
     '   create the list.'),
     ('2. Before `places_find`, tell the user how many places you will import and\n'
     '   that each imported place costs credits; they approve its price through\n'
     '   step 4. Use `places_find` to create the list.')),
    (('3. Use `places_fields` to see field and check rates. Quote the maximum for the\n'
     "   selected rows, fields and checks, and get the user's approval before\n"
     '   `places_fill` or `places_check`. Use'),
     ('3. Use `places_fields` to see fields, checks and their rates. The rates explain\n'
     '   what a field costs; agree the rows, fields and checks with the user, then\n'
     '   run `places_fill` or `places_check` through step 4. Use')),
    ((" For\n"
     "   the user's own file, use `places_upload_link`. Use `places_upload` only for\n"
     "   a small pasted table."),
     ("\n"
     "   Before any upload, tell the user the list goes to VOYGR's service,\n"
     "   and offer to leave out columns the job doesn't need.\n"
     "   If they haven't said what they want filled or checked, ask that first.\n"
     "   Explain that the job needs the name and address columns and any column\n"
     "   already in the list that they want filled or checked, even if it is partly\n"
     "   empty: without it, rows that already have a value count as empty and can\n"
     "   cost credits. VOYGR adds the column for a requested field the list doesn't\n"
     "   have. Never send a column they refused: if the job needs it, say so and\n"
     "   wait for their decision. For\n"
     "   the user's own file, use `places_upload_link`. If they leave columns out,\n"
     "   ask them to remove those columns from the file before they upload it. Use\n"
     "   `places_upload` only for a small pasted table, after the user answers, and\n"
     "   send only the columns they agreed to. If they have already seen this notice\n"
     "   and said what to send, don't ask again.")),
    (('4. A paid tool can return `needs_confirmation` with a `confirm_token` when its\n'
     "   quote exceeds the account's MCP confirmation limit. Show the quoted cost\n"
     '   and scope to the user. After the user confirms, call the same tool again\n'
     '   with that token.'),
     ('4. Every paid action asks the user first, with a price. Before the first paid\n'
     '   call, work out an "up to N credits" price from the free tools:\n'
     "   `places_count`'s price per place times the places to import, or\n"
     "   `places_fields`' per-place prices times the rows the call fills or checks\n"
     "   (for an `empty_only` fill, each field's empty rows). Show it with the scope\n"
     '   and get one approval. Then call the tool with `max_credits` set to that\n'
     '   price. If it answers `needs_confirmation`, the quote is higher: show it and\n'
     '   ask again.')),
    (('count and preview the same query for free'),
     ('count the same query for free')),
    (('Quote a small pilot fill if needed, and get\n'
     '   approval for its charge too.'),
     ('Run a small pilot fill if needed, through\n'
     '   Workflow step 4 like any paid action.')),
    (('3. Show the import scope, maximum charge and available credits. Get approval,\n'
     '   then import the approved rows.'),
     ('3. Show the import scope and available credits, then import the rows through\n'
     '   Workflow step 4, so the user approves one price.')),
    (('4. Quote the fill for the actual row count and selected fields. Check the'),
     ('4. Fill the actual rows and selected fields through Workflow step 4. Check the')),
    (('Show\n'
     '   the exact field description and a fresh quote, then wait for approval.'),
     ('Show\n'
     '   the exact field description with its price, and get one approval.')),
    # poi_enrichment#2288: ChatGPT made the file in order to offer it, or with
    # no reason but step 5.
    ("""5. Use `places_status` to follow a run, `places_rows` to read results, and
   `places_export` to export the list as a CSV file. Use `places_credits` to check balance and
   the assistant spend limit. Report empty answers and actual credits charged.
""", """5. Use `places_status` to follow a run and `places_rows` to read results. When
   the user asks for a CSV file or says yes to one, use `places_export`. Use
   `places_credits` to check balance and the assistant spend limit. Report empty
   answers and actual credits charged.
"""),
    ("""Offer the CSV
export from `places_export`.
""", """If the user
hasn't asked for a CSV file, offer one in words. Outside the qualified shortlist
workflow, call `places_export` only after the user asks for a file or says yes
to the offer.
"""),
]


class TestPluginPackaging(unittest.TestCase):
    def test_hermes_skill_metadata_is_string_valued(self):
        for key, value in frontmatter(SKILL)[0]["metadata"].items():
            self.assertIsInstance(value, str, key)

    def test_hermes_places(self):
        servers = json.loads((PLUGIN / "mcp.json").read_text())["mcpServers"]
        self.assertEqual(servers, {"places": {"type": "streamable-http", "url": "https://api.voygr.tech/places/mcp"}})
        manifest = json.loads((PLUGIN / "plugin.json").read_text())
        self.assertEqual(manifest.get("extensions", {}).get("com.nousresearch.hermes"),
                         {"servers": {"places": {"trust": "untrusted"}}})
        self.assertIn("hermes mcp login places", (PLUGIN / "README.md").read_text())
        self.assertIn(f"plugins/{PLUGIN.name}/README.md#hermes", (ROOT / "README.md").read_text())

    def test_plugin_has_only_allowed_files(self):
        files = [p for p in PLUGIN.rglob("*") if p.is_file()]
        self.assertTrue(files)
        for path in files:
            with self.subTest(path=str(path.relative_to(PLUGIN))):
                if path != OPENAI_YAML:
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
        # The two addresses a bare skill install needs to connect are allowed,
        # and the opt-out address, a legal requirement (as in the directory copy).
        skill = SKILL.read_text().replace(MCP_URL, "").replace(REPO_URL, "").replace("support@voygr.tech", "")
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
        self.assertEqual(section(plugin, "## Limits"), section(source, "## Limits"))
        expected = {h: section(source, h) for h in ("## Workflow", "## Qualified prospect shortlist",
                                                    "## Presenting results")}
        for old, new in WORKFLOW_CHANGES_SINCE_SNAPSHOT:
            hits = [h for h, body in expected.items() if old in body]
            self.assertEqual(len(hits), 1, old)
            self.assertEqual(expected[hits[0]].count(old), 1, old)
            expected[hits[0]] = expected[hits[0]].replace(old, new)
        for heading, body in expected.items():
            with self.subTest(section=heading):
                self.assertEqual(section(plugin, heading), body)
        self.assertRegex(plugin, r"(?m)^description: Find local business leads.* Use when finding US local businesses")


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
                          skill_version,
                          json.loads((PLUGIN / "plugin.json").read_text())["version"],
                          json.loads((ROOT / "gemini-extension.json").read_text())["version"],
                          json.loads((ROOT / ".cursor-plugin/plugin.json").read_text())["version"],
                          json.loads((PLUGIN / ".codex-plugin/plugin.json").read_text())["version"]},
                         {"0.3.12"})


AGENT_PLUGINS = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
AGENT_PLUGINS_MCP = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"
REPO_URL = "https://github.com/voygr-tech/local-business-leads"
COPILOT = ROOT / "copilot"
COPILOT_SKILLS = ["add-voygr-enrich-to-your-app",
                  "enrich-a-csv-in-this-repo", "crm-import-file"]


def load(path):
    return json.loads((ROOT / path).read_text())


def frontmatter(path):
    import yaml
    m = re.match(r"^---\n(.*?)\n---\n", path.read_text(), re.S)
    assert m, f"{path} has no frontmatter"
    return yaml.safe_load(m.group(1)), path.read_text()[m.end():]


class TestCopilotPackage(unittest.TestCase):
    """The copilot/ Agent Plugins package for GitHub Copilot's catalog."""

    def skill_files(self):
        return [COPILOT / "skills" / n / "SKILL.md" for n in COPILOT_SKILLS]

    def text_files(self):
        return [p for p in COPILOT.rglob("*") if p.is_file() and p.suffix in {".md", ".json"}]

    def test_manifest(self):
        m = load("copilot/plugin.json")
        allowed = {"$schema", "name", "version", "description", "author", "homepage",
                   "repository", "license", "keywords", "extensions"}
        self.assertLessEqual(set(m), allowed)
        self.assertEqual(m["$schema"], AGENT_PLUGINS)
        self.assertEqual(m["name"], "local-business-leads")
        self.assertEqual(m["version"], "0.5.2")
        self.assertTrue(m["description"].startswith("3 workflow skills ("))
        self.assertTrue(m["description"].endswith("on top of the hosted VOYGR places MCP server."))
        self.assertTrue(6 <= len(m["keywords"]) <= 10)
        for word in m["keywords"]:
            self.assertRegex(word, r"^[a-z0-9]+(-[a-z0-9]+)*$")
        main = manifest()
        for key in ("author", "homepage", "repository", "license"):
            with self.subTest(key=key):
                self.assertEqual(m[key], main[key])

    def test_mcp_json(self):
        self.assertEqual(load("copilot/mcp.json"),
                         {"$schema": AGENT_PLUGINS_MCP,
                          "mcpServers": {"places": {"type": "streamable-http", "url": MCP_URL}}})

    def test_skill_folders(self):
        self.assertEqual(sorted(p.name for p in (COPILOT / "skills").iterdir()),
                         sorted(COPILOT_SKILLS))
        for name in COPILOT_SKILLS:
            with self.subTest(skill=name):
                meta, _ = frontmatter(COPILOT / "skills" / name / "SKILL.md")
                self.assertEqual(meta["name"], name)
                self.assertEqual(meta["metadata"]["version"], "0.5.2")

    def test_no_broad_lead_search_skill(self):
        self.assertFalse((COPILOT / "skills/local-business-leads").exists())
        self.assertNotIn("find local business leads", load("copilot/plugin.json")["description"])
        readme = (ROOT / "README.md").read_text()
        for name in COPILOT_SKILLS:
            self.assertIn(f"`{name}`", readme)
        for path in self.skill_files():
            self.assertNotIn("`local-business-leads`", path.read_text())

    def test_each_workflow_rules_out_outreach(self):
        for path in self.skill_files():
            with self.subTest(skill=path.parent.name):
                text = " ".join(path.read_text().split())
                self.assertIn("Never send messages or email", text)
                self.assertIn("Never offer or ask for a way to send them", text)

    def test_live_enrichment_needs_approval_after_the_quote(self):
        text = (COPILOT / "skills/add-voygr-enrich-to-your-app/SKILL.md").read_text()
        steps = " ".join(section(text, "## Steps").split())
        self.assertIn("Show the user", steps)
        self.assertLess(steps.index("estimate_only: true"), steps.index("Show the user"))
        self.assertLess(steps.index("Show the user"), steps.index("ask for approval"))
        self.assertIn("Only after approval", steps)
        self.assertIn("If the scope changes, get a new quote and approval", steps)

    def test_csv_stays_with_us_input_and_server_results(self):
        text = " ".join(self.enrich_csv_text().split())
        self.assertIn("Decline requests for places outside the US", text)
        self.assertIn("Never use web search or your own knowledge", text)
        self.assertIn("daily assistant spend limit", text)

    def test_csv_requires_separate_approval_for_each_charge(self):
        text = " ".join(section(self.enrich_csv_text(), "## Spending credits").split())
        self.assertIn("Every paid run asks the user first, with a price", text)
        self.assertIn("never count as approval", text)
        self.assertLess(text.index("ask for approval once"), text.index("without `confirm_token`"))
        self.assertLess(text.index("without `confirm_token`"), text.index("Once the user has approved a price"))

    def test_skill_limits(self):
        for path in self.skill_files():
            with self.subTest(path=path.parent.name):
                self.assertLess(len(path.read_text().splitlines()), 500)
                meta, _ = frontmatter(path)
                for key, value in meta["metadata"].items():
                    self.assertIsInstance(value, str, key)

    def test_banned_copy(self):
        for path in self.text_files():
            text = path.read_text().lower()
            for phrase in ("public sources only", "verified data", "cited sources", "for each lead"):
                with self.subTest(path=str(path.relative_to(COPILOT)), phrase=phrase):
                    self.assertNotIn(phrase, text)

    def test_only_skill_2_mentions_api_key(self):
        skill2 = COPILOT / "skills/add-voygr-enrich-to-your-app"
        for path in self.text_files():
            if skill2 in path.parents:
                continue
            text = path.read_text()
            for needle in ("X-API-Key", "os.environ", "$VOYGR"):
                with self.subTest(path=str(path.relative_to(COPILOT)), needle=needle):
                    self.assertNotIn(needle, text)

    def test_enrich_skill_uses_only_public_endpoints(self):
        known = set(json.loads((ROOT / "tests/fixtures/openapi-paths.json").read_text()))
        pattern = re.compile(r"/(?:v1|signup)[\w/{}-]*")
        files = [p for p in (COPILOT / "skills/add-voygr-enrich-to-your-app").rglob("*")
                 if p.is_file() and p.suffix == ".md"]
        self.assertGreaterEqual(len(files), 3)
        seen = set()
        for path in files:
            for found in pattern.findall(path.read_text()):
                with self.subTest(path=path.name, endpoint=found):
                    self.assertIn(found.rstrip("/"), known)
                seen.add(found.rstrip("/"))
        self.assertLessEqual({"/v1/validate", "/v1/enrich", "/v1/jobs/validate", "/v1/jobs/enrich",
                              "/v1/jobs/{batch_id}", "/v1/usage", "/v1/pricing", "/signup",
                              "/signup/verify"}, seen)

    def test_enrich_client_reference_runs_its_own_tests(self):
        import os, subprocess, tempfile
        text = (COPILOT / "skills/add-voygr-enrich-to-your-app/references/python-client.md").read_text()
        blocks = re.findall(r"```python\n(.*?)```", text, re.S)
        self.assertEqual(len(blocks), 2)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "voygr_client.py").write_text(blocks[0])
            (tmp / "test_voygr_client.py").write_text(blocks[1])
            guard = tmp / "guard"
            guard.mkdir()
            (guard / "sitecustomize.py").write_text(
                "import socket\n"
                "def _no(*a, **k):\n    raise RuntimeError('network used in test')\n"
                "socket.socket.connect = _no\nsocket.getaddrinfo = _no\n")
            env = {k: v for k, v in os.environ.items() if k != "VOYGR_API_KEY"}
            env["PYTHONPATH"] = str(guard)
            r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(tmp), "-t", str(tmp)],
                               cwd=tmp, env=env, capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertRegex(r.stderr, r"Ran [1-9]\d* tests?")

    def test_enrich_signup_defaults_to_emailed_key(self):
        text = (COPILOT / "skills/add-voygr-enrich-to-your-app/SKILL.md").read_text()
        self.assertNotIn("Either way", text)
        section = text.split("## Getting a key")[1]
        self.assertLess(section.index("email_key"), section.index('"delivery": "code"'))
        self.assertLess(section.index("API Terms"), section.index("terms_presented"))
        for needle in ("/recover", "no new key", "explicitly asks", "once", "/signup/verify"):
            with self.subTest(needle=needle):
                self.assertIn(needle, section)
        self.assertLess(section.index("/recover"), section.index("explicitly asks"))

    def test_enrich_skill_keeps_key_out_of_code_and_separates_mcp(self):
        _, body = frontmatter(COPILOT / "skills/add-voygr-enrich-to-your-app/SKILL.md")
        for needle in ("never hard-code", ".env",
                       "enrich-a-csv-in-this-repo", "references/api.md", "references/python-client.md"):
            with self.subTest(needle=needle):
                self.assertIn(needle, body.lower() if needle == "never hard-code" else body)

    def test_each_skill_says_how_to_start(self):
        # Table: skill folder -> text its SKILL.md must contain. Later tasks add rows.
        starts = {"add-voygr-enrich-to-your-app": "/signup",
                  "enrich-a-csv-in-this-repo": "create one on the VOYGR website first",
                  "crm-import-file": "a VOYGR export CSV and a CRM export, both committed in this repository"}
        for name, needle in starts.items():
            with self.subTest(skill=name):
                self.assertIn(needle, (COPILOT / "skills" / name / "SKILL.md").read_text())

    def enrich_csv_text(self):
        return (COPILOT / "skills/enrich-a-csv-in-this-repo/SKILL.md").read_text()

    def test_enrich_csv_skill_never_overwrites(self):
        text = self.enrich_csv_text()
        self.assertIn("never overwrite", text.lower())
        self.assertIn("<name>.enriched.csv", text)
        self.assertRegex(text.lower(), r"ask[^.]*before replacing")

    def test_enrich_csv_skill_quotes_before_fill(self):
        text = self.enrich_csv_text()
        for tool in ("places_upload_link", "places_fill", "places_check", "places_rows", "places_export"):
            with self.subTest(tool=tool):
                self.assertIn(tool, text)
        # The quote and approval must come before the call instruction.
        self.assertLess(text.index("get the quote and the user's approval"),
                        text.index("only then call `places_fill`"))
        flat = " ".join(text.split())
        self.assertIn("call `places_fill` again with the same arguments and the `confirm_token`", flat)
        self.assertIn("anything other than `needs_confirmation`", flat)
        self.assertIn("`places_credits`", flat.split("## Spending credits")[1])
        self.assertIn("pass `limit=200`\n   and follow `cursor`", text)
        self.assertIn('rows="empty_only"', text)

    def test_enrich_csv_columns_lists_aliases(self):
        text = (COPILOT / "skills/enrich-a-csv-in-this-repo/references/columns.md").read_text()
        for field in ("name", "address", "city", "state", "zip", "phone", "website"):
            with self.subTest(field=field):
                self.assertRegex(text, rf"(?m)^\|\s*`{field}`\s*\|")


CRM_FIXTURES = ROOT / "tests/fixtures/crm"
CRM_SKILL = COPILOT / "skills/crm-import-file"


def read_csv(path):
    import csv
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


class TestCrmDedupe(unittest.TestCase):
    """Skill 4: the dedupe rule in references/dedupe.md, run on committed fixtures."""

    def test_crm_dedupe_fixture(self):
        from crm_dedupe import find_duplicates
        voygr = read_csv(CRM_FIXTURES / "voygr_export.csv")
        crm = read_csv(CRM_FIXTURES / "hubspot_export.csv")
        self.assertEqual((len(voygr), len(crm)), (8, 5))
        self.assertEqual(find_duplicates(voygr, crm), [1, 4, 6])

    def test_near_miss_is_in_crm_and_kept(self):
        from crm_dedupe import find_duplicates
        voygr = read_csv(CRM_FIXTURES / "voygr_export.csv")
        crm = read_csv(CRM_FIXTURES / "hubspot_export.csv")
        self.assertIn("Sunrise Bakery", [r["name"] for r in voygr])
        self.assertIn("Sunrise Bakery", [r["Company name"] for r in crm])
        kept = set(range(len(voygr))) - set(find_duplicates(voygr, crm))
        self.assertIn(3, kept)
        self.assertEqual(voygr[3]["name"], "Sunrise Bakery")

    def test_normalizers(self):
        from crm_dedupe import normalize_address, normalize_domain, normalize_name
        self.assertEqual(normalize_name("Joe's Pizza, LLC"), "joes pizza")
        self.assertEqual(normalize_name("Acme Co."), "acme")
        self.assertEqual(normalize_name(""), "")
        self.assertEqual(normalize_domain("https://www.Acme.com/about/"), "acme.com")
        self.assertEqual(normalize_domain("acme.com"), "acme.com")
        self.assertEqual(normalize_domain(""), "")
        self.assertEqual(normalize_address("123  Main Street", "90210-1234"), "123 main st 90210")
        self.assertEqual(normalize_address("", "90210"), "")

    def test_empty_domains_and_blank_rows_never_match(self):
        from crm_dedupe import find_duplicates
        v = [{"name": "", "website": "", "address": "", "zip": ""}]
        c = [{"Company name": "", "Company domain name": "", "Street address": "", "Postal code": ""}]
        self.assertEqual(find_duplicates(v, c), [])
        self.assertEqual(find_duplicates([], c), [])

    def test_shared_host_domains_do_not_match(self):
        from crm_dedupe import find_duplicates
        crm = [{"Company name": "Other Biz", "Company domain name": "https://facebook.com/otherbiz",
                "Street address": "9 Elm St", "Postal code": "10001"}]
        for site in ("https://facebook.com/joespizza", "https://m.facebook.com/joespizza",
                     "joes.wixsite.com/pizza"):
            v = [{"name": "Joe's Pizza", "website": site, "address": "1 Main St", "zip": "90210"}]
            with self.subTest(site=site):
                self.assertEqual(find_duplicates(v, crm), [])
        # Same business on a shared host still matches by name and address.
        same = [{"name": "Other Biz", "website": "facebook.com/other", "address": "9 Elm Street", "zip": "10001"}]
        self.assertEqual(find_duplicates(same, crm), [0])

    def test_shared_host_helper(self):
        from crm_dedupe import is_shared_host
        for d in ("facebook.com", "m.facebook.com", "sites.google.com", "x.square.site"):
            self.assertTrue(is_shared_host(d), d)
        for d in ("notfacebook.com", "acme.com", "facebook.com.evil.example", ""):
            self.assertFalse(is_shared_host(d), d)

    def test_salesforce_headers_and_case_insensitive(self):
        from crm_dedupe import find_duplicates
        v = [{"name": "Acme Plumbing", "website": "", "address": "55 Pine Road", "zip": "78702"}]
        sf = [{"name": "ACME PLUMBING INC", "WEBSITE": "", "billingstreet": "55 Pine Rd",
               "BILLINGPOSTALCODE": "78702-1111"}]
        self.assertEqual(find_duplicates(v, sf), [0])

    def dedupe_tables(self):
        text = (CRM_SKILL / "references/dedupe.md").read_text()
        rows = re.findall(r"(?m)^\| (name|domain|street|zip) \| `([^`]+)` \| `([^`]+)` \|$", text)
        return text, {f: (h, s) for f, h, s in rows}

    def test_crm_header_table_matches_references_and_code(self):
        import crm_dedupe
        _, table = self.dedupe_tables()
        self.assertEqual(table, {k: v for k, v in crm_dedupe.CRM_HEADERS.items()})
        for crm, idx in (("hubspot", 0), ("salesforce", 1)):
            ref = (CRM_SKILL / f"references/{crm}.md").read_text()
            for field, headers in table.items():
                with self.subTest(crm=crm, field=field):
                    self.assertRegex(ref, rf"(?m)^\| .* \| `{re.escape(headers[idx])}` \|$")

    def test_shared_hosts_listed_in_reference(self):
        import crm_dedupe
        text = (CRM_SKILL / "references/dedupe.md").read_text().split("## Shared hosts")[1]
        for h in crm_dedupe.SHARED_HOSTS:
            with self.subTest(host=h):
                self.assertIn(f"`{h}`", text)

    def test_crm_dedupe_matches_reference_text(self):
        import crm_dedupe
        text = (CRM_SKILL / "references/dedupe.md").read_text()
        for fn in ("normalize_name", "normalize_domain", "normalize_address", "find_duplicates"):
            with self.subTest(fn=fn):
                self.assertIn(f"`{fn}`", text)
                self.assertTrue(callable(getattr(crm_dedupe, fn)))
        steps = ("1. Lowercase.\n2. Delete apostrophes (`Joe's` becomes `joes`); turn every other punctuation\n"
                 "   mark into a space.\n3. Drop the words `inc`, `llc` and `co`.\n4. Collapse runs of spaces.",
                 "1. Lowercase and trim.\n2. Strip the scheme (`https://`).\n"
                 "3. Strip everything from the first `/`, `?` or `#`.\n4. Strip a leading `www.`.",
                 "1. Lowercase the street, remove punctuation, collapse whitespace.",
                 "3. Append the first five digits of the postal code.")
        for step in steps:
            with self.subTest(step=step[:30]):
                self.assertIn(step, text)
        self.assertEqual(crm_dedupe.SUFFIXES, {"inc", "llc", "co"})
        for word, abbr in crm_dedupe.USPS.items():
            with self.subTest(word=word):
                self.assertRegex(text, rf"(?m)^\| {word} \| `{abbr}` \|$")

    def test_crm_skill_is_local_only(self):
        text = "".join(p.read_text() for p in CRM_SKILL.rglob("*.md"))
        self.assertNotRegex(text, r"places_\w+")
        self.assertNotIn("/v1/", text)

    def test_crm_skill_steps(self):
        text = (CRM_SKILL / "SKILL.md").read_text()
        for needle in ("E.164", "+1", "<name>.<crm>-import.csv", "references/hubspot.md",
                       "references/salesforce.md", "references/dedupe.md", "kept", "dropped"):
            with self.subTest(needle=needle):
                self.assertIn(needle, text)

    def test_crm_references_cite_docs(self):
        for name in ("hubspot", "salesforce"):
            text = (CRM_SKILL / f"references/{name}.md").read_text()
            with self.subTest(crm=name):
                self.assertRegex(text, r"https://\S+")


class TestSkillListings(unittest.TestCase):
    """What skill crawlers and ClawHub/OpenClaw read from the skill folder."""

    def test_only_one_skill_file_in_repo(self):
        # agentskill.sh and similar crawlers list any SKILL.md (or other
        # Markdown with a name: frontmatter) as a skill.
        import subprocess
        tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True,
                                 text=True, check=True).stdout.splitlines()
        # The one exception is the Claude directory copy, which Claude needs as a
        # SKILL.md; it has the same name and description, so crawlers show the
        # same listing rather than a misnamed one.
        allowed = {str(SKILL.relative_to(ROOT)),
                   "claude-directory/skills/local-business-leads/SKILL.md",
                   *(f"copilot/skills/{n}/SKILL.md" for n in COPILOT_SKILLS)}
        for rel in tracked:
            if rel in allowed or not rel.lower().endswith(".md"):
                continue
            with self.subTest(path=rel):
                self.assertNotIn("skill", Path(rel).name.lower())
                self.assertNotRegex((ROOT / rel).read_text(), r"\A---\s*\n(?:.*\n)*?name:")
        self.assertTrue(allowed <= set(tracked))

    def test_source_fixture_is_not_a_skill_file(self):
        self.assertTrue(SOURCE_SKILL.is_file())
        self.assertNotEqual(SOURCE_SKILL.suffix.lower(), ".md")
        self.assertFalse((ROOT / "tests/fixtures/prospecting-0.2.6-SKILL.md").exists())

    def test_openai_yaml_points_at_icon_in_skill_folder(self):
        text = OPENAI_YAML.read_text()
        # Only icon keys: display_name or short_description would replace the
        # listing's name and summary.
        lines = [l for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")]
        self.assertEqual(lines[0], "interface:")
        keys = {}
        for line in lines[1:]:
            match = re.fullmatch(r'  (\w+): "\./([^"]+)"', line)
            self.assertIsNotNone(match, line)
            keys[match.group(1)] = match.group(2)
        self.assertEqual(set(keys), {"icon_small", "icon_large"})
        for key, rel in keys.items():
            with self.subTest(key=key):
                icon = SKILL_DIR / rel
                self.assertTrue(icon.is_file())
                self.assertNotIn("..", rel)
                data = icon.read_bytes()
                self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
                self.assertLessEqual(len(data), 512 * 1024)  # ClawHub's icon limit

    def test_openclaw_metadata(self):
        fields, _ = frontmatter(SKILL)
        block = fields["clawdis"]
        self.assertEqual(block["homepage"], REPO_URL)
        self.assertRegex(block["emoji"], r"^\S+$")
        self.assertEqual(block["os"], ["linux", "macos", "windows"])
        for field in ("requires", "primaryEnv", "envVars", "hermes"):
            self.assertNotIn(field, str(fields))

    def test_openclaw_tags_cover_search_phrases(self):
        tags = frontmatter(SKILL)[0]["clawdis"]["tags"]
        self.assertEqual(len(tags), len(set(tags)))
        for word in ("local-business-leads", "lead-generation", "prospecting"):
            with self.subTest(word=word):
                self.assertIn(word, tags)

    def test_description_carries_search_phrases(self):
        # Gemini's gallery and Claude's search match text in the description
        # (VOYG-1438 study: Leads was missing for "lead generation" and "prospecting").
        for path in ("gemini-extension.json", "plugins/local-business-leads/.claude-plugin/plugin.json"):
            description = json.loads((ROOT / path).read_text())["description"]
            for phrase in ("local business leads", "lead generation", "prospecting"):
                with self.subTest(path=path, phrase=phrase):
                    self.assertIn(phrase, description)

    def test_keywords_match_across_manifests(self):
        # Copilot and Cursor build category filters from keywords.
        expected = manifest()["keywords"]
        self.assertEqual(len(expected), len(set(expected)))
        for word in ("prospecting", "lead-generation", "local-business-leads"):
            with self.subTest(word=word):
                self.assertIn(word, expected)
        paths = {
            ".claude-plugin/marketplace.json": lambda d: d["plugins"][0]["keywords"],
            ".cursor-plugin/plugin.json": lambda d: d["keywords"],
            "plugins/local-business-leads/plugin.json": lambda d: d["keywords"],
            "plugins/local-business-leads/.codex-plugin/plugin.json": lambda d: d["keywords"],
        }
        for path, get in paths.items():
            with self.subTest(path=path):
                self.assertEqual(get(json.loads((ROOT / path).read_text())), expected)

    def test_skill_says_how_to_connect_without_plugin(self):
        body = section(SKILL.read_text(), "## Connect without the plugin")
        for item in (MCP_URL, "Streamable HTTP", "places", "OpenClaw", "browser"):
            with self.subTest(item=item):
                self.assertIn(item, body)


class TestCodex(unittest.TestCase):
    """Codex reads plugin.json at the plugin root and this overlay for its listing."""

    def setUp(self):
        self.c = json.loads((PLUGIN / ".codex-plugin/plugin.json").read_text())

    def test_identity_matches_claude(self):
        claude = manifest()
        for key in ("name", "version", "homepage", "repository",
                    "license", "keywords", "author"):
            with self.subTest(key=key):
                self.assertEqual(self.c[key], claude[key])

    def test_description_has_no_pricing_line(self):
        # OpenAI's listing rules allow no pricing in the copy (Eng Lead, VOYG-1438 01a29276).
        claude = manifest()["description"]
        pricing = " Completed lookups can be charged without an answer."
        self.assertIn(pricing, claude)
        expected = claude.replace(pricing, "")
        for key, value in (("description", self.c["description"]),
                           ("longDescription", self.c["interface"]["longDescription"])):
            with self.subTest(key=key):
                self.assertEqual(value, expected)
                self.assertNotIn("charged", value)
                self.assertNotIn("credit", value.lower())

    def test_interface(self):
        i = self.c["interface"]
        self.assertEqual(i["displayName"], DISPLAY_NAME)
        self.assertEqual(i["shortDescription"], SHORT_DESCRIPTION)
        self.assertLessEqual(len(i["shortDescription"]), 30)
        self.assertEqual(i["developerName"], "VOYGR")
        self.assertEqual(i["privacyPolicyURL"], "https://voygr.tech/privacy-policy/")
        self.assertTrue(i["websiteURL"].startswith("https://"))
        self.assertTrue(i["longDescription"])
        self.assertTrue(i["capabilities"])
        # Codex keeps at most 3 prompts of up to 512 characters.
        self.assertTrue(1 <= len(i["defaultPrompt"]) <= 3)
        for prompt in i["defaultPrompt"]:
            self.assertLessEqual(len(prompt), 512)
        for key in ("composerIcon", "logo"):
            with self.subTest(key=key):
                self.assertTrue(i[key].startswith("./"))
                self.assertTrue((PLUGIN / i[key]).is_file())

    def test_skills_and_mcp(self):
        self.assertEqual(self.c["skills"], "./skills/")
        self.assertTrue((PLUGIN / self.c["skills"] / manifest()["name"] / "SKILL.md").is_file())
        self.assertEqual(self.c["mcpServers"], {"places": {"type": "http", "url": MCP_URL}})

    def test_readme_codex_install(self):
        readme = (ROOT / "README.md").read_text()
        for line in ("codex plugin marketplace add voygr-tech/local-business-leads",
                     "codex plugin add local-business-leads@voygr",
                     "codex mcp login places"):
            with self.subTest(line=line):
                self.assertIn(line, readme)


class TestOtherClients(unittest.TestCase):
    """Manifests for GitHub Copilot, Gemini CLI, Cursor and Kiro."""

    def test_agent_plugins_manifest_is_closed_and_matches_claude(self):
        # GitHub Copilot's marketplace gate reads Agent Plugins 1.0.0
        # plugin.json at the plugin root; its schema allows only these fields.
        m = load("plugins/local-business-leads/plugin.json")
        allowed = {"$schema", "name", "version", "description", "author", "homepage",
                   "repository", "license", "keywords", "extensions"}
        self.assertLessEqual(set(m), allowed)
        self.assertEqual(m["$schema"], AGENT_PLUGINS)
        claude = manifest()
        for key in ("name", "version", "description", "author", "homepage",
                    "repository", "license", "keywords"):
            with self.subTest(key=key):
                self.assertEqual(m[key], claude[key])
        for word in m["keywords"]:
            self.assertRegex(word, r"^[a-z0-9]+(-[a-z0-9]+)*$")

    def test_agent_plugins_mcp_json(self):
        mcp = load("plugins/local-business-leads/mcp.json")
        self.assertEqual(mcp, {"$schema": AGENT_PLUGINS_MCP,
                               "mcpServers": {"places": {"type": "streamable-http",
                                                         "url": MCP_URL}}})

    def test_agent_plugins_skill_location(self):
        # Copilot loads skills only from skills/<name>/SKILL.md at the plugin root.
        self.assertEqual(SKILL, PLUGIN / "skills" / manifest()["name"] / "SKILL.md")
        self.assertTrue(SKILL.is_file())

    def test_gemini_extension(self):
        g = load("gemini-extension.json")
        self.assertEqual(g["name"], "local-business-leads")
        self.assertEqual(g["version"], manifest()["version"])
        self.assertEqual(g["description"], manifest()["description"])
        # Gemini CLI picks Streamable HTTP from httpUrl; url alone means SSE.
        self.assertEqual(g["mcpServers"], {"places": {"httpUrl": MCP_URL}})
        self.assertNotIn("settings", g)  # browser sign-in, no API key
        self.assertTrue((ROOT / g["contextFileName"]).resolve() == SKILL.resolve())

    def test_cursor_plugin(self):
        # Field lists from cursor/plugins schemas/plugin.schema.json, which sets
        # additionalProperties: false on the manifest and on author.
        cursor_fields = {
            "name", "displayName", "description", "version", "minClientVersions",
            "author", "publisher", "homepage", "repository", "license", "logo",
            "keywords", "category", "tags", "commands", "agents", "skills",
            "rules", "hooks", "variables", "mcpServers",
        }
        c = load(".cursor-plugin/plugin.json")
        claude = manifest()
        self.assertLessEqual(set(c), cursor_fields)
        self.assertLessEqual(set(c["author"]), {"name", "email"})
        self.assertEqual(c["author"]["name"], claude["author"]["name"])
        self.assertEqual(c["name"], "local-business-leads")
        self.assertEqual(c["displayName"], DISPLAY_NAME)
        for key in ("version", "description", "homepage", "repository",
                    "license", "keywords"):
            with self.subTest(key=key):
                self.assertEqual(c[key], claude[key])
        self.assertEqual(c["mcpServers"], {"places": {"type": "http", "url": MCP_URL}})
        for path in c["skills"]:
            self.assertTrue((ROOT / path / "SKILL.md").is_file())
        self.assertTrue((ROOT / c["logo"]).is_file())

    def test_readme_kiro_link_installs_the_places_server(self):
        from urllib.parse import parse_qs, urlparse
        readme = (ROOT / "README.md").read_text()
        link = re.search(r"\]\((https://kiro\.dev/launch/mcp/add\?[^)]+)\)", readme)
        self.assertIsNotNone(link, "README needs an Add to Kiro link")
        query = parse_qs(urlparse(link.group(1)).query)
        self.assertEqual(query["name"], ["voygr-places"])
        self.assertEqual(json.loads(query["config"][0]),
                         {"url": MCP_URL, "disabled": False, "autoApprove": []})

    def test_readme_has_privacy_and_support(self):
        # Kiro's registry requires both in the repository README.
        readme = (ROOT / "README.md").read_text()
        self.assertIn("https://voygr.tech/privacy-policy/", readme)
        self.assertIn("support@voygr.tech", readme)
        self.assertTrue(readme.startswith(f"# {DISPLAY_NAME}\n"))


DIRECTORY = ROOT / "claude-directory"


def directory_skill_from_main():
    """The main skill without the OpenClaw metadata and the ClawHub connect steps."""
    text = SKILL.read_text()
    text = re.sub(r"\nclawdis:\n(?:  .*\n)+", "\n", text)
    return re.sub(r"## Connect without the plugin\n.*?(?=## )", "", text, flags=re.S)


class TestClaudeDirectory(unittest.TestCase):
    """claude-directory/ is the folder submitted to Claude's plugin directory.

    Anthropic's policy check refused PlaceCall 6.5.6 for "commands or web
    addresses in the plugin's text" (VOYG-1312), so this copy carries no
    addresses in its text. Links stay in plugin.json's link fields.
    """

    def test_skill_matches_main_skill(self):
        self.assertEqual((DIRECTORY / "skills/local-business-leads/SKILL.md").read_text(),
                         directory_skill_from_main(),
                         "regenerate claude-directory's SKILL.md from the main skill")

    def test_manifest_matches_main_manifest(self):
        # Only the description differs: the directory shows it as the
        # listing's tagline (Eng Lead, VOYG-1438 01a29003).
        directory = json.loads((DIRECTORY / ".claude-plugin/plugin.json").read_text())
        main = manifest()
        self.assertEqual({k: v for k, v in directory.items() if k != "description"},
                         {k: v for k, v in main.items() if k != "description"})

    def test_listing_tagline(self):
        directory = json.loads((DIRECTORY / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(directory["description"], DIRECTORY_TAGLINE)
        for word in ("local business leads", "dentists in Austin", "owner", "email",
                     "phone", "CSV", "removed", "plain English", "POS",
                     "legitimate interest", "never sends email", "credit quote"):
            with self.subTest(word=word):
                self.assertIn(word.lower(), DIRECTORY_TAGLINE.lower())

    def test_listing_shows_the_approved_name(self):
        # The directory portal shows displayName, or "Local Business Leads"
        # without it; the approved name keeps "VOYGR:" (VOYG-1408, 01a2832a).
        for path in (DIRECTORY / ".claude-plugin/plugin.json",
                     ROOT / "plugins/local-business-leads/.claude-plugin/plugin.json"):
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertEqual(json.loads(path.read_text())["displayName"], DISPLAY_NAME)

    def test_text_has_no_web_addresses_or_commands(self):
        address = re.compile(r"https?://|www\.|\b[\w-]+\.(?:tech|com|dev|io|net|org)\b")
        command = re.compile(r"(?<![\w`])/(?:mcp|plugin)\b|\binstall|\bnpm\b|\bcurl\b|```", re.IGNORECASE)
        files = list(DIRECTORY.rglob("*.md"))
        self.assertEqual(len(files), 3)
        for path in files:
            # The opt-out address is a legal requirement, not a web address.
            text = path.read_text().replace("support@voygr.tech", "")
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertIsNone(address.search(text))
                self.assertIsNone(command.search(text))
        description = json.loads((DIRECTORY / ".claude-plugin/plugin.json").read_text())["description"]
        with self.subTest(file="plugin.json description"):
            # v0.3.6 was refused for an email address in the description of a
            # live plugin, so the description carries no address at all.
            self.assertNotIn("@", description)
            self.assertIsNone(address.search(description))
            self.assertIsNone(command.search(description))

    def test_readme_keeps_disclosures(self):
        readme = (DIRECTORY / "README.md").read_text()
        self.assertTrue(readme.startswith(f"# {DISPLAY_NAME}\n"))
        for item in ("publicly available sources", "legitimate interest",
                     "support@voygr.tech", "privacy policy", "third-party AI models",
                     "currently run by"):
            with self.subTest(item=item):
                self.assertIn(item, readme)

    def test_icon_and_license(self):
        icon = DIRECTORY / manifest()["icon"]
        self.assertEqual(icon.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
        self.assertTrue((DIRECTORY / "LICENSE.md").is_file())

    def test_main_skill_still_has_connect_steps(self):
        # ClawHub's copy needs the address; only the directory copy drops it.
        self.assertIn(MCP_URL, section(SKILL.read_text(), "## Connect without the plugin"))
        self.assertNotIn(MCP_URL, directory_skill_from_main())


LEADS_SKILL_COPIES = [SKILL, DIRECTORY / "skills/local-business-leads/SKILL.md"]
COPILOT_CSV_SKILL = COPILOT / "skills/enrich-a-csv-in-this-repo/SKILL.md"


class TestScope(unittest.TestCase):
    """The AI stays inside VOYGR's results (Eng Lead, VOYG-1438 01a295e3).
    Codex runs on Dec 20 filled a London list from the web, swapped VOYGR
    bakeries for web results and implied it would send emails."""

    def scope(self, path):
        return " ".join(section(path.read_text(), "## Scope").split())

    def test_every_copy_has_the_same_scope_before_the_workflow(self):
        for path in LEADS_SKILL_COPIES:
            with self.subTest(path=str(path.relative_to(ROOT))):
                text = path.read_text()
                self.assertLess(text.index("\n## Scope\n"), text.index("\n## Workflow\n"))
                self.assertEqual(self.scope(path), self.scope(SKILL))

    def test_us_only_declines_and_says_so(self):
        self.assertRegex(self.scope(SKILL), r"(?i)US places only")
        self.assertRegex(self.scope(SKILL), r"(?i)decline .*and say (so|why)")

    def test_never_fills_from_web_search_or_own_knowledge(self):
        s = self.scope(SKILL)
        self.assertRegex(s, r'(?i)never fill, replace or "?correct"? a value .*web search')
        self.assertRegex(s, r"(?i)your own knowledge")
        self.assertRegex(s, r"(?i)never swap in businesses found another way")

    def test_reports_status_as_the_server_returns_it(self):
        s = self.scope(SKILL)
        self.assertIn("`unresolved`", s)
        self.assertRegex(s, r"(?i)as the server returns it")
        self.assertRegex(s, r"(?i)no answer")

    def test_never_sends_messages(self):
        self.assertRegex(self.scope(SKILL), r"(?i)never sends? messages or email")

    def test_never_offers_a_way_to_send(self):
        # LN3, Dec 21: after the fill, Codex asked for "an email-sending
        # connection" and opened the plugin-management skill (Eng Lead 01a29862).
        s = self.scope(SKILL)
        self.assertRegex(s, r"(?i)never offers? or asks? for a way to send them")
        self.assertRegex(s, r"(?i)email connection")
        self.assertRegex(s, r"(?i)another plugin")
        self.assertRegex(s, r"(?i)offers? the CSV export instead")

    def test_removal_request_gets_voygrs_route(self):
        # poi_enrichment#1898, Dec 26 rerun: ChatGPT asked for the business's
        # name and address and gave no route; the server instructions carry
        # it, but ChatGPT did not use them (Eng Lead, VOYG-1515 01a2b20e).
        s = self.scope(SKILL)
        self.assertRegex(s, r"(?i)asks VOYGR to remove, correct or stop returning")
        self.assertRegex(s, r"(?i)email support@voygr\.tech")
        self.assertRegex(s, r"(?i)nothing has been removed")
        self.assertRegex(s, r"(?i)never use those tools for such a request")

    def test_a_row_an_answer_calls_closed_is_shown_closed(self):
        # poi_enrichment#1994, Dec 26 rerun: Torchy's (closed in 2018) read
        # name and address "Confirmed" with a phone and no closed flag, while
        # its own booking answer said it had closed. The model judges what
        # the answer means, so no list of words (VOYG-463).
        s = self.scope(SKILL)
        self.assertRegex(s, r"(?i)any answer on a row says the business has closed")
        self.assertRegex(s, r"(?i)mark that row closed wherever you show it")
        self.assertRegex(s, r"(?i)never present its phone, website or contacts as a way to reach an open business")
        self.assertRegex(s, r"(?i)check confirms the name and the place.*does not say the business is open")


class TestConfirmStep(unittest.TestCase):
    """The server asks before every paid call that carries no agreed price
    (ZBVO-452, spend_gate). The Leads skill sends the agreed price; the Copilot
    CSV skill still sends the confirm token."""

    def workflow(self, path):
        return " ".join(section(path.read_text(), "## Workflow").split())

    def test_every_paid_call_is_priced_first_and_carries_the_price(self):
        # poi_enrichment#1897 and #1997: a permission box shown before any price
        # was denied, and a second one showed a code. The price comes from the
        # free tools, and one paid call carries it (Eng Lead, VOYG-1515 01a2c001).
        for path in LEADS_SKILL_COPIES:
            with self.subTest(path=str(path.relative_to(ROOT))):
                w = self.workflow(path)
                self.assertRegex(w, r"(?i)every paid action asks the user first, with a price")
                self.assertRegex(w, r'(?i)work out an "up to N credits" price from the free tools')
                # Greptile, local-business-data#7: an empty_only fill is priced
                # on the empty rows.
                self.assertRegex(w, r"(?i)for an `empty_only` fill, each field's empty rows")
                self.assertIn("get one approval. Then call the tool with `max_credits` set to that price. "
                              "If it answers `needs_confirmation`, the quote is higher: show it and ask again.", w)
                self.assertNotIn("confirm_token", path.read_text())

    def test_no_leads_skill_promises_a_free_look_at_the_places(self):
        # The places appear only after the paid import. Told to "preview" a
        # search for free, an assistant sent a paid call with no price
        # (Eng Lead, VOYG-1515 01a2c126).
        for path in LEADS_SKILL_COPIES:
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertNotIn("preview", path.read_text().lower())
                self.assertIn("count the same query for free",
                              self.section_text(path, "## Qualified prospect shortlist"))

    def test_a_csv_is_made_only_when_the_user_asks_for_it(self):
        # poi_enrichment#2288: told to "offer the CSV export from
        # `places_export`", ChatGPT made the file to show a download button,
        # and the user got a file box nobody asked for. A yes to the offer
        # counts as asking, someone who asked already isn't offered it again,
        # and the shortlist workflow needs the export itself (Eng Lead,
        # VOYG-1515 01a2cc08 and 01a2cc10).
        for path in LEADS_SKILL_COPIES:
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertIn("5. Use `places_status` to follow a run and `places_rows` to read results. "
                              "When the user asks for a CSV file or says yes to one, use `places_export`. "
                              "Use `places_credits`", self.workflow(path))
                self.assertTrue(self.section_text(path, "## Presenting results").endswith(
                    "If the user hasn't asked for a CSV file, offer one in words. Outside the qualified "
                    "shortlist workflow, call `places_export` only after the user asks for a file or says "
                    "yes to the offer."))
                self.assertIn("Export every row, including empty and failed answers.",
                              self.section_text(path, "## Qualified prospect shortlist"))

    def section_text(self, path, heading):
        return " ".join(section(path.read_text(), heading).split())

    def test_one_approval_on_the_servers_quote(self):
        # Eng Lead 01a297c8: asking before the first call and again on the
        # server's quote is two approvals for one charge, with two numbers.
        for path in LEADS_SKILL_COPIES:
            for heading in ("## Workflow", "## Qualified prospect shortlist"):
                with self.subTest(path=str(path.relative_to(ROOT)), section=heading):
                    text = self.section_text(path, heading)
                    self.assertNotRegex(text, r"(?i)approval before (calling|`places_)")
                    self.assertNotRegex(text, r"(?i)quote the (maximum|fill)")
                    self.assertNotRegex(text, r"(?i)get approval(, then import| for its charge)")
                    self.assertNotRegex(text, r"(?i)maximum charge")

    def test_no_skill_forbids_a_price_before_the_first_paid_call(self):
        for path in (*LEADS_SKILL_COPIES, COPILOT_CSV_SKILL):
            with self.subTest(path=str(path.relative_to(ROOT))):
                text = " ".join(path.read_text().split())
                self.assertNotRegex(text, r"(?i)work out (a|an estimate or a) (total )?price yourself")
                self.assertNotRegex(text, r"(?i)before (that first call|requesting the free quote)")
                self.assertNotRegex(text, r"(?i)server's quote")
                self.assertRegex(text, r"(?i)get one approval|ask for approval once")

    def test_the_copilot_csv_workflow_prices_first_too(self):
        text = " ".join(section(COPILOT_CSV_SKILL.read_text(), "## Spending credits").split())
        self.assertRegex(text, r'(?i)work out an "up to N credits" price from `places_fields`')
        self.assertRegex(text, r"(?i)for an `empty_only` fill, each field's empty rows")
        self.assertRegex(text, r"(?i)if the quote is higher than the approved price, show the new quote word for word and ask again")
        self.assertLess(text.index("ask again"), text.index("Once the user has approved a price at least as high as the quote"))
        self.assertRegex(text, r"(?i)a fill never authorizes a check")

    def test_no_confirmation_limit_wording_left(self):
        import subprocess
        tracked = subprocess.run(["git", "ls-files", "*.md"], cwd=ROOT, capture_output=True,
                                 text=True, check=True).stdout.splitlines()
        for path in (ROOT / rel for rel in tracked):
            with self.subTest(path=str(path.relative_to(ROOT))):
                text = " ".join(path.read_text().split())
                self.assertNotIn("confirmation limit", text)


class TestUploadNotice(unittest.TestCase):
    """ClawHub's scan flagged that an upload sends the user's list to VOYGR
    without saying so first (Eng Lead, VOYG-1438 01a2b69a)."""

    NOTICE = ("Before any upload, tell the user the list goes to VOYGR's service, "
              "and offer to leave out columns the job doesn't need.")

    def test_notice_comes_before_the_first_upload_tool(self):
        for path in (*LEADS_SKILL_COPIES, COPILOT_CSV_SKILL):
            with self.subTest(path=str(path.relative_to(ROOT))):
                workflow = " ".join(section(path.read_text(), "## Workflow").split())
                self.assertEqual(workflow.count(self.NOTICE), 1)
                self.assertLess(workflow.index(self.NOTICE), workflow.index("`places_upload"))

    def workflow(self, path):
        return " ".join(section(path.read_text(), "## Workflow").split())

    # Greptile P1: an offer to drop columns means nothing if the table has
    # already gone (Eng Lead, VOYG-1438 01a2b6a7).
    def test_a_pasted_table_waits_for_the_answer(self):
        for path in LEADS_SKILL_COPIES:
            with self.subTest(path=str(path.relative_to(ROOT))):
                w = self.workflow(path)
                self.assertIn("Use `places_upload` only for a small pasted table, after the user "
                              "answers, and send only the columns they agreed to.", w)
                self.assertIn("If they have already seen this notice and said what to send, don't ask again.", w)

    def test_dropped_columns_leave_the_file_before_the_upload(self):
        for path in LEADS_SKILL_COPIES:
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertRegex(self.workflow(path),
                                 r"(?i)if they leave columns out, ask them to remove those columns "
                                 r"from the file before they upload it")

    def test_copilot_uploads_a_trimmed_copy(self):
        steps = re.split(r"(?m)^(?=\d+\. \*\*)", section(COPILOT_CSV_SKILL.read_text(), "## Workflow"))
        find, upload = (" ".join(steps[n].split()) for n in (1, 3))
        self.assertIn("**Find the CSV.**", find)
        self.assertRegex(find, r"skip [^.]*`\*\.upload\.csv`")
        self.assertIn("**Upload the file.**", upload)
        copy = upload.index("save a copy with only the agreed columns as `<name>.upload.csv`")
        self.assertLess(copy, upload.index("Call `places_upload_link`"))
        for pattern in (r"have them upload that copy",
                        r"if `<name>\.upload\.csv` already exists, ask [^.]*before replacing it",
                        r"temporary copy to delete after the upload, and not to commit it",
                        r"enriched file will not have the left-out columns",
                        r"drop the CSV file from the repository, or only the trimmed copy if they left columns out,"):
            with self.subTest(pattern=pattern):
                self.assertRegex(upload, "(?i)" + pattern)

    def test_the_user_decides_which_columns_go(self):
        # Greptile P1s: without a partly filled column, an empty_only fill
        # prices the rows that already have a value (local-business-data#8);
        # so the job is agreed first (local-business-leads#17), and what it
        # needs never overrides a refusal (local-business-data#8).
        rules = ("If they haven't said what they want filled or checked, ask that first. "
                 "Explain that the job needs the name and address columns and any column already in "
                 "the list that they want filled or checked, even if it is partly empty: without it, "
                 "rows that already have a value count as empty and can cost credits. VOYGR adds the "
                 "column for a requested field the list doesn't have. Never send a column they refused: "
                 "if the job needs it, say so and wait for their decision.")
        for path in (*LEADS_SKILL_COPIES, COPILOT_CSV_SKILL):
            with self.subTest(path=str(path.relative_to(ROOT))):
                w = self.workflow(path)
                self.assertIn(self.NOTICE + " " + rules, w)
                self.assertLess(w.index(rules), w.index("`places_upload"))
                self.assertNotRegex(w, r"(?i)(^|[.] |always )keep the name and address")

    def test_copilot_never_falls_back_to_the_original(self):
        # Greptile P1, PR #17: no copy (declined or failed) must not mean the
        # untrimmed file is uploaded.
        w = self.workflow(COPILOT_CSV_SKILL)
        guard = w.index("When columns are left out, give the link only once the copy exists "
                        "and has only the agreed columns.")
        self.assertLess(guard, w.index("Call `places_upload_link`"))
        self.assertIn("If it can't be made, offer another name ending in `.upload.csv` or stop; "
                      "never fall back to the original file.", w)
        self.assertIn("drop the CSV file from the repository, or only the trimmed copy if they left columns out,", w)
        self.assertNotIn("if you made one", w)


if __name__ == "__main__":
    unittest.main()
