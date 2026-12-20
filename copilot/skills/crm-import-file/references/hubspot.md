# HubSpot import columns

Output file: `<name>.hubspot-import.csv`. One row per kept VOYGR row, with these
headers in this order. HubSpot maps columns to properties by header on import,
so the header text is the property label.

| VOYGR column | HubSpot header | Object |
|---|---|---|
| `name` | `Company name` | Company |
| `website` (as a domain) | `Company domain name` | Company |
| `phone` (E.164) | `Phone number` | Company |
| `address` | `Street address` | Company |
| `city` | `City` | Company |
| `state` | `State/Region` | Company |
| `zip` | `Postal code` | Company |
| first word of `owner_name` | `First name` | Contact |
| rest of `owner_name` | `Last name` | Contact |
| `email` | `Email` | Contact |

Notes:

- A company needs a `Company name` or a `Company domain name`; a contact needs
  `Email`. Leave the contact columns blank when the VOYGR row has no email.
- `Company domain name` takes the bare domain, with no scheme, `www.` or path.
- Use one file for companies and a second file only if the user wants contacts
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
