# VOYGR REST API reference (the 8 operations this skill uses, plus signup)

Base URL: `https://api.voygr.tech`. Send `X-API-Key: <key>` on every request except `GET /v1/pricing`, `POST /signup` and `POST /signup/verify`. All bodies are JSON.

## Errors

Every JSON error carries three top-level fields: `code` (stable, branch on it), `message` (for people) and `request_id` (quote it to support). Other fields an error already carried (`error`, `error_code`, `success`, `detail`, `validation_timestamp`) are unchanged.

| Status | Meaning |
| --- | --- |
| 400 | Invalid request. Correct the fields before retrying. |
| 401 | Missing or invalid X-API-Key. |
| 402 | Not enough credits, or the estimate exceeds the request's ceiling. `FREE_API_CREDITS_USED`: a key can spend only up to 2,500 of a new account's free credits; the body has `needed_credits` and `free_api_credits_left`. Any purchase of credits lifts the limit. |
| 403 | The key lacks the entitlement this operation requires (`/v1/enrich` needs `enrich` or `deep_research`), or the key is expired (`GET /v1/usage`). |
| 409 | `IDEMPOTENCY_CONFLICT`: this Idempotency-Key was already used with a different body. |
| 422 | `/v1/enrich`: `VALIDATION_ERROR` (coordinates could not be resolved to a location) or `FIELD_REJECTED` (an attribute asks for something the service does not research; `rejected_fields` names it). `/v1/jobs/enrich`: same, remove or rephrase the named attributes. Nothing is charged. |
| 429 | Rate limit: wait and follow `Retry-After` when returned. Keys are limited to 10 requests per second and 120 requests per minute. `BATCH_CONCURRENCY_LIMIT` (job submits): the key already has 20 jobs in progress; wait `retry_after_seconds` (no Retry-After header). |
| 502, 504 | The service behind the gateway failed or did not answer. Plain calls: nothing is charged, retry later. Job submits: the job may still have been created, so retry promptly with the same `Idempotency-Key` and body. |

`error_code` values seen on validate responses: `VALIDATION_ERROR`, `MODEL_ERROR`, `EXTERNAL_API_ERROR`. An operational-status failure can return HTTP 503 with `operational_status_unavailable`; retry.

## POST /v1/validate

Validate one place's existence and operating status. Body `POIValidateRequest`:

- `poi_name` (string, required, 1 to 200 chars)
- `id` (string, max 100), `street` (max 300), `city` (max 200), `region` (max 200), `postcode` (max 40), `country` (2-letter ISO code), `address` (max 500; alias `freeform_address`)
- `latitude` (-90 to 90), `longitude` (-180 to 180). Optional but recommended.

Response 200 `POIValidateResponse`:

- `success` (bool), `id`, `error`, `error_code`, `request_id`, `validation_timestamp`
- `existence_confidence` (0 to 1 or null; 0.5 or more means the place exists)
- `existence`: the same value as `confidence`, plus an `explanation` list of codes
- `operational_status`: `status` is one of `open`, `closed`, `unknown`, `not_exists`. Use `status` for the decision. `closure_confidence` (null for `unknown` and `not_exists`; not a probability), `closure_reason` (permanent, temporary, relocated, replaced, dissolved, unspecified; null unless closed), `explanation` (codes: `closure_signal`, `no_closure_signal`, `undetermined`, `not_assessed`; ignore unknown codes)
- `warnings`: list of `{code, message}`. `LOCATED_FROM_COORDINATES`: no address was sent, so results are less reliable.

## POST /v1/enrich

One place (flat) or a list. Send exactly one of `poi_name` or `pois`. The shape you send decides the shape you get back. A body with no `attributes` (and no per-place attributes) or an unknown top-level key is refused with 400 and charged nothing.

Body `UnifiedEnrichRequest`:

- Flat place: `id`, `poi_name` (1 to 200), `street`, `city`, `region`, `postcode`, `country`, `address`, `latitude`, `longitude`, `registered_address`
- `pois`: 1 to 10 places, each `UnifiedEnrichPOI` (same address fields, `poi_name` required, optional per-place `attributes`, `verify_name`, `verify_address`, `verify_registered_address`, `verify_coordinates`, `split_address`)
- `attributes`: 1 to 20 items, each a string or `{name, description, value_type, allowed_values, include}`. Standard attributes: `opening_hours`, `phone`, `website`, `facebook`, `instagram`, `tiktok`, `x`, `email`, `existence`, `open_closed`. Any other name is a research field. `owners` and `key_people` are lists of people; `include` (max 3 of `phone`, `email`, `linkedin`) looks up each person's contacts.
- Flags (all default false): `include_summary` (flat only; returns `place_summary`), `validate_existence`, `verify_name`, `verify_address`, `verify_registered_address`, `verify_coordinates`, `split_address`, `verify_identity` (deprecated; use `verify_name` and `verify_address`), `estimate_only` (dry run: no run, no charge, returns `meta.estimated_credits`)
- `response_format`: `attributes` (default) or `cell`. Flat only.
- `sample` (int, at least 1; list only: process and bill only the first N), `max_credits` (int; rejected with 402 before running if exceeded)

Flat response `POIEnrichResponse`: `success`, `id`, `attributes` (name to result), `status` (existence block), `operational_status`, `place_summary`, `address_parts`, `enrichment_timestamp`, `error`, `error_code`, `request_id`, `meta`.

An attribute result (`EnrichedAttribute`): `value` (null if not found), `as_of`, `confidence` (`high`, `medium`, `low`; null when value is null), `abstain_reason` (`independent_business`, `no_parent_company`, `not_found`, `unverified`, `failed`), `served_from` (`index` or `research`), `index_age_days`. With `cell` format each is a `ResultCell`: `value`, `confidence`, `status` (`confirmed`, `estimated`, `unconfirmed`, `cost_capped`, `rejected`), `abstain_reason`, `parts`, `served_from`, `index_age_days`.

List response `DeepResearchResponse`: `success`, `rows`, `meta`, `enrichment_timestamp`, `error`, `error_code`, `request_id`. Each row: `id`, `poi_name`, `identity`, `address_checks`, `address_parts`, `status` (`enriched`, `abstain`, `error`, `cost_capped`), `outcome` (`enriched` if any attribute was confirmed, else `abstain`; null on error), `fields` (name to result; null when the row errored), `error`. A row never fails the whole request.

`meta`: `stopped_reason` (`completed`, `cost_capped`, `agent_unavailable`, `estimate_only`), `estimated_credits`.

Owner fields: `owners` (people with `name` and `role`) and `owner_org` are mutually exclusive per place; an abstention is a normal result.

Billing: you pay per field asked for, at the prices in `GET /v1/pricing`. A failed lookup is free. Opening hours, phone, website, email and the socials together cost at most the standard-set price. `verify_name` and `verify_address` share one lookup (1 extra credit per row); `verify_registered_address` costs 1 more.

## POST /v1/jobs/validate

Body `ValidateJobSubmit`: `pois` (1 to 10,000 `POIValidateRequest` items, required). Headers: `Idempotency-Key` (optional). Each result row follows the `POST /v1/validate` response.

## POST /v1/jobs/enrich

Body `EnrichJobSubmit`: `pois` (1 to 10,000 `EnrichJobRow`, required). Each row is the flat `/v1/enrich` body for one place, with its own `attributes` (1 to 20, required). Unknown keys are refused. Headers: `Idempotency-Key` (optional). Each row is charged as its `/v1/enrich` call would be; failed rows are free; unused credits are released. A standard attribute the quick extraction leaves empty is also researched at no extra charge, so such rows take minutes rather than seconds.

Both job submits return `ValidationJobSubmitResponse`: `batch_id`, `type`, `status`, `created_at`, `total_items`, `eta_seconds`, `eta_completion_at`.

Retry an uncertain submission promptly with the same `Idempotency-Key` and identical body. Replay applies only while the idempotency record is retained and the job is not cancelled; reusing a key after cancellation or retention expiry can create new work and charges. A different body with the same key returns 409 `IDEMPOTENCY_CONFLICT`.

## GET /v1/jobs/{batch_id}

Response `ValidationJobStatus`: `batch_id`, `type`, `status`, `created_at`, `started_at`, `completed_at`, `total_items`, `progress` (`processed`, `succeeded`, `failed`), `eta_seconds`, `eta_completion_at`, `results`, `error`, `error_code`.

Job states (`status`): `queued`, `running`, `completed`, `failed`, `cancelled`.

When `completed`, `results` is `{format: "jsonl.gz", total_items, files: [{url, size_bytes, sha256, expires_at}]}`. The url is presigned and expires in about 15 minutes; poll again for a fresh one. The file is gzipped JSON Lines, one result line per input row, in input order.

## DELETE /v1/jobs/{batch_id}

Request cancellation of a queued or running job (any type). Rows already processed are kept, billed and downloadable; unprocessed rows are not charged. Response `ValidationJobDeleteResponse`: `batch_id`, `status`.

## GET /v1/usage

Response `UsageResponse` (key required). Fields used here: `tier`, `quota_limit` (credits, not requests), `current_usage`, `remaining` (same as `available`), `available`, `owed`, `percentage_used`, `reset_date`, `period` (`lifetime` for self-serve keys), `status` (`active`, `revoked`, `suspended`), `free_api_credits_left` (null when the account has no such limit), `balance_text`, `enrichment` (per-field pricing). `available` already excludes holds of requests in progress.

## GET /v1/pricing

No key needed. Response `PricingCard`: `unit`, `rates` (list of `{key, label, credits, credits_range, per, hold, operator_owned, routes, note}`; render by `key`), `enrichment` (per-field table and the standard-set cap), `free` (what a new account gets), `packs_url`, `docs_url`, `per_key_rates_url`. Cacheable for five minutes.

## POST /signup

No key needed. Body `SignupRequest`: `email` (required, max 320), `name` (optional), `delivery` (`email_key` default, or `code`), `terms_presented` (`email_key` only: set true only if you showed the person the API Terms and Privacy Policy first).

- `email_key`: the key is emailed; the response (`success`, `message`) never contains it and looks the same for every address.
- `code`: a 6-digit code is emailed. Response: `success`, `verification_id`, `expires_in_seconds` (600), `message`. At most 3 codes per address per 24 hours; past that the response looks the same but no email goes out.

Errors: 422 (disposable or undeliverable address, or malformed body; nothing sent), 429 (too many signups from this IP), 503 (could not send the email).

## POST /signup/verify

No key needed. Body `SignupVerifyRequest`: `verification_id` (required, 1 to 64 chars of letters, digits, `_`, `-`), `code` (required; spaces and dashes are ignored). A code works for 10 minutes or 5 attempts, and only once. Entering it accepts the API Terms.

Response 200 `SignupVerified` (sent with `Cache-Control: no-store`): `success`, `api_key` (shown once, not emailed), `created`, `replaced_previous_key` (true: the address already had an account and its previous key no longer works), `opening_balance` (only when `created`), `message`.

Errors: 400 `CODE_INCORRECT` (`attempts_remaining` says how many tries are left) or `CODE_INVALID_OR_EXPIRED` (start again with `POST /signup`); 403 (account suspended); 409 `KEY_EXPIRED` or `ACCOUNT_WITHOUT_PLACECALL` (both need support); 422 (code not 6 digits or malformed `verification_id`); 500 (could not replace the key); 503 (`SIGNUP_CAPPED`, `SIGNUP_VERIFY_UNAVAILABLE`, `account_status_unavailable`; after a 503 the same code still works until it expires).
