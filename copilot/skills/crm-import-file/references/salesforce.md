# Salesforce import columns

Output file: `<name>.salesforce-import.csv`. One row per kept VOYGR row. The
Data Import Wizard maps columns to fields, and the headers below are the
Account and Contact field names from the Salesforce field reference, so the
wizard can match them. Show the user the mapping screen's result before they
confirm the import.

Account file (the default):

| VOYGR column | Salesforce header |
|---|---|
| `name` | `Name` |
| `phone` (E.164) | `Phone` |
| `website` (as a domain; the full URL for a shared host) | `Website` |
| `address` | `BillingStreet` |
| `city` | `BillingCity` |
| `state` | `BillingState` |
| `zip` | `BillingPostalCode` |

Contact file (only when the user asks for contacts; add the account `Name` too):

| VOYGR column | Salesforce header |
|---|---|
| first word of the first person in `owners` | `FirstName` |
| rest of the first person's name | `LastName` |
| `email` | `Email` |

Notes:

- Accounts and contacts are separate import types in the wizard. Write the
  account file by default; write contacts to a second file
  (`<name>.salesforce-contacts-import.csv`) only when the user asks, and
  include the account `Name` there so they can be matched.
- Contact `LastName` is required. Skip a contact row with no owner.

Source gap, to be checked by the user: when this file was written, Salesforce's
help and developer pages returned a 403 or a script-only shell to automated
fetches, so the exact CSV headers the Data Import Wizard auto-matches could not
be read from the page text. The names above come from the Account and Contact
field reference as search results quoted it (`BillingStreet`, `BillingCity`,
`BillingState`, `BillingPostalCode`, `Website`, `Phone`). Say so to the user,
and have them confirm the mapping in the wizard.

Sources:

- Account field reference:
  https://developer.salesforce.com/docs/platform/field-reference/references/field-reference/salesforce-field-reference-account.html
- Import field mapping:
  https://help.salesforce.com/s/articleView?id=xcloud.field_mapping_for_other_data_sources_and_organization_import.htm&type=5
