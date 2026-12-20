---
name: add-voygr-enrich-to-your-app
description: "Add VOYGR's place enrichment and validation API to your own app: generate a client for the enrich, validate and bulk job endpoints, with a mocked test. Use when a developer wants VOYGR data inside their own code."
license: MIT
metadata:
  version: "0.4.0"
  author: voygr-tech
---

# add-voygr-enrich-to-your-app

Write code that calls the VOYGR REST API from the user's own application: enrich a place (phone, website, opening hours, email, socials, owners), validate that a place exists and is open, or run either over a list as a bulk job.

## When to use this skill

Use it when the developer wants VOYGR data inside their own code, for example "add VOYGR enrichment to my signup flow" or "validate the places in my database every night".

Do not use it for the user's own lookups in chat. Those go through this plugin's MCP tools: use the `find-local-business-leads` workflow (the local-business-leads skill) to find businesses, or `enrich-a-csv-in-this-repo` to fill in a file. Never call this REST API yourself to answer the user's question, and never run the code you write against the live API without the opt-in in step 5.

## Before you start

1. Read `references/api.md` for the endpoints, request fields, response fields and error codes. Use only what it lists. If a field or endpoint is not there, do not use it.
2. Read `references/python-client.md` for the reference client and its mocked test. It is Python; port the same shape to the repo's language.
3. The user needs an API key. If they have none, offer a free one through `/signup` (see "Getting a key"). Do not ask them to paste a key into the chat.

## Steps

1. **Detect the language.** Look at the repo (`pyproject.toml`, `requirements.txt`, `package.json`, `go.mod`, `Gemfile`, `pom.xml`) and match its HTTP library, test runner, folder layout and error style. If there is no code yet, ask which language to use.
2. **Add one client module.** Follow the reference: `enrich`, `validate`, `submit_enrich_job`, `wait_for_job`. Send the key in the `X-API-Key` header and set a timeout on every request. Raise a typed error that carries the HTTP status, the `code`, the `message` and the `request_id` from the error body.
3. **Read the key from an environment variable.** Use `VOYGR_API_KEY` (in Python, `os.environ`). Never hard-code a key. Also never print or log it, never put it in a test fixture. Add `.env` to `.gitignore` if the repo uses one, and never commit `.env`. Add a `VOYGR_API_KEY=` placeholder with no value to an example env file if the repo has one.
4. **Add a test with a mocked HTTP layer.** Cover a successful call, an error body, and a job that moves from `queued` to `completed`. The tests must pass with no key and no network.
5. **Offer one opt-in live call.** After the tests pass, ask the user whether to make a single live `POST /v1/enrich` call with one place and one attribute. Do it only on a yes, with the key already in their environment. Before it, call `GET /v1/pricing` or send `estimate_only: true` and tell them the cost in credits. If they say no, stop.

## Choosing an endpoint

| Need | Endpoint | Notes |
| --- | --- | --- |
| One place, answer now | `POST /v1/enrich` with `poi_name` | Flat response. Up to 10 places per request with `pois`. |
| One place, is it open | `POST /v1/validate` | Read `operational_status.status`, not the confidence numbers. |
| Many places | `POST /v1/jobs/enrich` or `POST /v1/jobs/validate` | 1 to 10,000 places per job. Returns a `batch_id`; poll `GET /v1/jobs/{batch_id}`. Cancel with `DELETE /v1/jobs/{batch_id}`. |
| Check balance | `GET /v1/usage` | Needs the key. |
| Quote a cost | `GET /v1/pricing` | No key needed. |

Rules for jobs: send an `Idempotency-Key` header on submit, and on a 502 or 504 retry with the same key and the same body. Poll with growing waits (the reference caps them at 30 seconds), stop on `completed`, `failed` or `cancelled`, and give up after a timeout instead of looping forever. When `completed`, download `results.files[]` urls promptly; they expire in about 15 minutes and a fresh poll returns a new one. The file is gzipped JSON Lines, one result per input row, in input order.

Handle these in the client: 401 (bad key), 402 (not enough credits; `FREE_API_CREDITS_USED` has `needed_credits` and `free_api_credits_left`), 422 `FIELD_REJECTED` (remove the field named in `rejected_fields`), 429 (wait for `Retry-After`; `BATCH_CONCURRENCY_LIMIT` waits `retry_after_seconds`), 502 and 504 (nothing is charged on a plain call; retry later).

Treat every value as possibly null. An attribute can come back empty with an `abstain_reason`; the code must handle that and must not assume a row has a phone, email or owner. A row inside a list or job can have `status` of `error` while the other rows succeed.

## Getting a key

Without a key, only `GET /v1/pricing` and signup work. To get a free key for the user:

1. Ask for their email address, and tell them VOYGR will email them a 6-digit code.
2. `POST /signup` with `{"email": "...", "delivery": "code"}`. The response has a `verification_id`. A code works for 10 minutes.
3. Ask the user for the code. `POST /signup/verify` with `{"verification_id": "...", "code": "..."}`. Entering the code accepts the API Terms, so say so first.
4. The `api_key` in the response is shown once. Tell the user to put it in their own environment as `VOYGR_API_KEY` (a `.env` file that is gitignored is fine). Do not write it into any file for them, do not echo it back, and do not paste it into code.

If they would rather not do this through you, `delivery` `email_key` emails the key to them instead. Either way, an address that already has an account gets its key replaced by `/signup/verify`; warn them before verifying.

## What to tell the user at the end

- Which files you added and which tests pass.
- Which environment variable the code reads, and that no key is in the repo.
- The cost per place for what they asked for, from `GET /v1/pricing`, so they know what a bulk job will spend.
- That the opt-in live call was run or skipped.
