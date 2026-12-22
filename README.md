# VOYGR: Local Business Leads

A plugin for Claude Code, Codex, Gemini CLI, Cursor and Kiro that finds US local businesses by type and city and gets the
owner's name, business email and phone number. It searches 16M+ US places and
also reports open/closed status and hours. It runs on the VOYGR places MCP
server (`https://api.voygr.tech/places/mcp`) and signs you in to your VOYGR
account in the browser. No API key is needed.

## Install in Claude Code

```
/plugin marketplace add voygr-tech/local-business-leads
/plugin install local-business-leads@voygr
```

On first use, sign in to your VOYGR account when the `places` connector asks.
If you have no account, create one at https://app.voygr.tech.

## Install in Codex

Run these in your shell:

```
codex plugin marketplace add voygr-tech/local-business-leads
codex plugin add local-business-leads@voygr
codex mcp login places
```

The last command opens the browser sign-in.

## Install in Gemini CLI

```
gemini extensions install https://github.com/voygr-tech/local-business-leads
```

## Install in Kiro

[![Add to Kiro](https://kiro.dev/images/add-to-kiro.svg)](https://kiro.dev/launch/mcp/add?name=voygr-places&config=%7B%22url%22%3A%22https%3A%2F%2Fapi.voygr.tech%2Fplaces%2Fmcp%22%2C%22disabled%22%3Afalse%2C%22autoApprove%22%3A%5B%5D%7D)

## Other clients

Hermes 1.0.0 or later: `hermes plugins install voygr-tech/local-business-leads/plugins/local-business-leads --enable`, then [sign in to VOYGR](plugins/local-business-leads/README.md#hermes).

- **GitHub Copilot (CLI and VS Code):** `copilot/` is an
  Agent Plugins package (`plugin.json`, `mcp.json`, `skills/`). In Copilot CLI:
  `copilot plugin install voygr-tech/local-business-leads:copilot`.
- **Cursor:** `.cursor-plugin/plugin.json` at the repository root.
- **OpenClaw (ClawHub skill):** the skill alone carries no server. Add the
  server below in Settings, then MCP, with OAuth sign-in.
- **Any other MCP client:** add `https://api.voygr.tech/places/mcp` as a remote
  (Streamable HTTP) server and sign in when asked.

Every client uses the same server and the same browser sign-in, so no API key
is stored anywhere.

## Privacy and support

- Privacy policy: https://voygr.tech/privacy-policy/
- Support: support@voygr.tech

## What's here

- `plugins/local-business-leads/`: the plugin for Claude Code and Codex. It holds Markdown, JSON and PNG files,
  plus the skill's `agents/openai.yaml`, which gives ClawHub and Codex its icon.
  `.codex-plugin/plugin.json` there is the Codex listing.
- `copilot/`: three developer workflows for GitHub Copilot.
  - `add-voygr-enrich-to-your-app` builds an API client with mocked tests.
  - `enrich-a-csv-in-this-repo` fills missing fields in a new CSV.
  - `crm-import-file` removes duplicates and maps a VOYGR export to HubSpot or Salesforce.
- `claude-directory/`: the copy submitted to Claude's plugin directory. Its
  text has no web addresses or commands, which Claude's policy check refuses;
  tests keep it in sync with the main plugin. Submissions track a
  `directory-<version>` tag, not `main`.
- `gemini-extension.json`: the Gemini CLI extension.
- `.cursor-plugin/plugin.json`: the Cursor plugin.
- `.claude-plugin/marketplace.json`: the Claude Code marketplace that installs it.
- `tests/`: packaging tests for the directory's rules.

The same server also backs [VOYGR Prospecting](https://github.com/voygr-tech/prospecting),
which has setup for ChatGPT, other MCP clients and API-key installs.
This plugin's workflow is a copy of that plugin's (v0.2.6);
`tests/fixtures/prospecting-0.2.6-SKILL.md.txt` pins it (a `.txt` file, so
skill crawlers don't list it as a skill).

## Develop

```
python3 -m unittest discover -s tests -v
claude plugin validate --profile directory --strict plugins/local-business-leads
claude plugin validate --profile directory --strict claude-directory
claude plugin validate .
```

Bump the version in every manifest (`.claude-plugin/plugin.json`, `plugin.json`,
`marketplace.json`, `gemini-extension.json`, `.cursor-plugin/plugin.json`,
`.codex-plugin/plugin.json`) and
the skill together. The tests check that they agree.

## License

MIT. See [LICENSE](LICENSE).
