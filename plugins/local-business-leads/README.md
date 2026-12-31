# VOYGR: Local Business Leads

Find US local businesses by type and city, and get the owner's name, business
email and phone number. 16M+ US places, with open/closed status and hours.

The plugin adds the `local-business-leads` skill and connects the VOYGR places
MCP server. The server uses your VOYGR account and credit balance. You sign
in once in your browser and do not need an API key.

## Getting started

Sign in to your VOYGR account in your browser when the plugin's connector
asks. If you have no account, create one at https://app.voygr.tech.

## Try it

> Find 20 independent jewelers in Austin, TX. For each, get the owner's name
> and email and whether they sell lab-grown diamonds.

Claude counts the matches for free, tells you what the import and the lookups
cost, and asks before it spends credits.

## When to use it

Use the plugin to build lead lists: more places than a quick map search
shows, owners' names and emails, a list you save and export, or more fields
filled in on that list. For a quick question such as "dentists in Boise with
their phone numbers", the assistant may answer with its own maps search. To
use the plugin for a question like that, name VOYGR in it: "Use VOYGR to find
dentists in Boise, Idaho with their phone numbers."

## Costs

- Counting places and reading results are free.
- Importing places into a list charges per place.
- Filling fields charges per completed lookup. A completed lookup can be
  charged even when it finds no answer. Failed lookups are free.

## Where the data comes from

Owner and key-people fields return the business contact details of named
people: name, role, business email and business phone. VOYGR collects this
information from publicly available sources, such as business websites,
public business registries and other public web pages. It also comes from
phone calls VOYGR places to the business itself and, where applicable, from
third-party data providers.

VOYGR relies on its legitimate interest in providing business-to-business
prospecting services, and holds only people's professional details.

A business owner or key person can ask VOYGR to stop returning their details
by emailing support@voygr.tech. After verifying the request, VOYGR removes
their contact details and stops returning them through this plugin. The same
address handles requests to see or correct the information. VOYGR cannot
recall copies that customers have already exported. See the
[VOYGR privacy policy](https://voygr.tech/privacy-policy/).

## AI models

When you fill fields, VOYGR sends the place and your field request to
third-party AI models, which write the answers from the sources VOYGR finds.
These models are currently run by Google.

## Other clients

Setup for Codex, Claude Chat, ChatGPT and other MCP clients is in the
[project page](https://github.com/voygr-tech/prospecting#readme).

## Hermes

Use Hermes 1.0.0 or later. Once you enable the plugin, run
`hermes mcp login places` and sign in to VOYGR in your browser.

If you use both Local Business Leads and Local Business Data, enable
both before signing in. Run the login command once. You may see a
duplicate server warning because both plugins share one `places` connection.

Hermes sends your searches and field requests to `api.voygr.tech`.
Imports and completed lookups cost VOYGR credits.
Hermes asks for approval even for free calls. Choose **Once** to review
each call, or decline to stop it.

## License

MIT. See [LICENSE.md](LICENSE.md).
