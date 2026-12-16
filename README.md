# VOYGR: Local Business Leads

A Claude plugin that finds US local businesses by type and city and gets the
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

## What's here

- `plugins/local-business-leads/`: the plugin submitted to Claude's directory.
  It holds only Markdown, JSON and PNG files.
- `.claude-plugin/marketplace.json`: the Claude Code marketplace that installs it.
- `tests/`: packaging tests for the directory's rules.

The same server also backs [VOYGR Prospecting](https://github.com/voygr-tech/prospecting),
which has setup for Codex, ChatGPT, other MCP clients and API-key installs.
This plugin's workflow is a copy of that plugin's (v0.2.6);
`tests/fixtures/prospecting-0.2.6-SKILL.md` pins it.

## Develop

```
python3 -m unittest discover -s tests -v
claude plugin validate --profile directory --strict plugins/local-business-leads
claude plugin validate .
```

Bump the version in `plugin.json`, `marketplace.json` and the skill together.

## License

MIT. See [LICENSE](LICENSE).
