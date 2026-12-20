# CSV columns to place fields

Match each CSV header to a place field, ignoring case, spaces, underscores and
hyphens. If two headers fit one field, or none fits `name` or `address`, ask
the user which column to use. Never guess.

| Place field | Common headers |
|---|---|
| `name` | name, business name, business, company, company name, account name, dba, store, location name, venue |
| `address` | address, street, street address, address 1, address line 1, addr, location address, mailing address |
| `city` | city, town, locality, municipality |
| `state` | state, st, province, region, state code |
| `zip` | zip, zip code, zipcode, postal code, postcode |
| `phone` | phone, phone number, telephone, tel, mobile, main phone, contact phone |
| `website` | website, web site, url, site, domain, homepage, web address |
| `owners` | owners, owner, owner name, owner names, contact name |
| `email` | email, email address, e-mail, contact email |

## Fields that can be filled

Use the names `places_fields` returns for the list. They usually include:

- `phone`
- `website`
- `opening_hours`
- owner and contact fields (owner name, email), where found
- `business_status`: open, temporarily closed or permanently closed

When the CSV already has a column for a field, `places_fill` with
`rows="empty_only"` fills only its empty cells. If the list has no column for
a chosen field, report that field as "not in your CSV" and do not count it:
a filter on a column the list lacks reads 0.
