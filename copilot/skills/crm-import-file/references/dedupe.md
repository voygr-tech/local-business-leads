# Dedupe rule

Compare each VOYGR row with every row of the committed CRM export. Normalize
both sides the same way, then apply the match rule. The reference
implementation is `tests/crm_dedupe.py` in the plugin's repository; this text
and that code say the same thing.

## `normalize_name`

1. Lowercase.
2. Delete apostrophes (`Joe's` becomes `joes`); turn every other punctuation
   mark into a space.
3. Drop the words `inc`, `llc` and `co`.
4. Collapse runs of spaces.

`Joe's Pizza, LLC` becomes `joes pizza`.

## `normalize_domain`

1. Lowercase and trim.
2. Strip the scheme (`https://`).
3. Strip everything from the first `/`, `?` or `#`.
4. Strip a leading `www.`.

`https://www.Acme.com/about/` becomes `acme.com`. A blank website stays blank.

## `normalize_address`

1. Lowercase the street, remove punctuation, collapse whitespace.
2. Replace each word with its USPS abbreviation from this table:

| Word | USPS |
|---|---|
| street | `st` |
| avenue | `ave` |
| road | `rd` |
| boulevard | `blvd` |
| drive | `dr` |
| lane | `ln` |
| court | `ct` |
| suite | `ste` |
| north | `n` |
| south | `s` |
| east | `e` |
| west | `w` |

3. Append the first five digits of the postal code. If the street or the
   postal code is blank, the address key is blank.

`123  Main Street`, `90210-1234` becomes `123 main st 90210`.

## `find_duplicates`

A VOYGR row is a duplicate, and is dropped, when either holds:

- its normalized domain equals a CRM row's normalized domain, and is not blank;
- its normalized name equals a CRM row's, and its normalized street+postal
  code equals that CRM row's, and neither is blank.

Anything else is kept. The same name with a different postal code is a
different place and is kept. Record the reason for each drop (`domain` or
`name+address`) and the CRM row that matched.
