# HubSpot import columns

Output file: `<name>.hubspot-import.csv`. One row per kept VOYGR row, with these
headers in this order. HubSpot maps columns to properties by header on import,
so the header text is the property label.

Company file (the default):

| VOYGR column | HubSpot header |
|---|---|
| `name` | `Company name` |
| `website` (as a domain; left empty for a shared host) | `Company domain name` |
| `website` (full URL) | `Website URL` |
| `phone` (E.164) | `Phone number` |
| `address` | `Street address` |
| `city` | `City` |
| `state` | `State/Region` |
| `zip` | `Postal code` |

Contact file (only when the user asks for contacts):

| VOYGR column | HubSpot header |
|---|---|
| first word of the first person in `owners` | `First name` |
| rest of the first person's name | `Last name` |
| `email` | `Email` |

Notes:

- A company needs a `Company name` or a `Company domain name`; a contact needs
  `Email`. Leave the contact columns blank when the VOYGR row has no email.
- `Company domain name` takes the bare domain, with no scheme, `www.` or path.
- Write the company file by default, and the contact file
  (`<name>.hubspot-contacts-import.csv`) only if the user wants contacts
  imported separately; HubSpot imports one object type per file.

Sources, each fetched and read on 2026-12-20:

- Import file set-up (required headers `Email`, `First name`, `Last name`; a
  company needs `Name` or `Company domain name`):
  https://knowledge.hubspot.com/import-and-export/set-up-your-import-file
- Default company properties (labels `Company name`, `Company domain name`,
  `Phone number`, `Street address`, `City`, `State/Region`, `Postal code`):
  https://knowledge.hubspot.com/properties/hubspot-crm-default-company-properties
- Default contact properties (labels `First name`, `Last name`, `Email`):
  https://knowledge.hubspot.com/properties/hubspots-default-contact-properties
