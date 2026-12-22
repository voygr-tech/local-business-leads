# Reference Python client

This is a reference for you to adapt, not a module shipped with the plugin. Put it in the user's repo (for example `voygr_client.py`), or port the same shape to their language. It uses only the Python standard library, so there is nothing to install. If the repo already uses `requests` or `httpx`, rewrite `_request` with that instead and keep everything else.

The key comes from the environment variable `VOYGR_API_KEY`. The code never contains a key, never prints one, and never logs request headers.

## voygr_client.py

```python
import gzip
import json
import os
import time
import urllib.error
import urllib.request

BASE_URL = "https://api.voygr.tech"
REQUEST_TIMEOUT_S = 60
TERMINAL = {"completed", "failed", "cancelled"}


class VoygrError(Exception):
    """An error response. Carries the fields every VOYGR error body has."""

    def __init__(self, status, body, retry_after=None):
        body = body if isinstance(body, dict) else {}
        self.status = status
        # Seconds to wait before retrying a 429: the Retry-After header, or
        # retry_after_seconds in the body (BATCH_CONCURRENCY_LIMIT). None if neither.
        wait = retry_after if retry_after is not None else body.get("retry_after_seconds")
        try:
            self.retry_after = float(wait) if wait is not None else None
        except (TypeError, ValueError):
            self.retry_after = None
        self.code = body.get("code")
        self.message = body.get("message")
        self.request_id = body.get("request_id")
        self.body = body
        super().__init__(f"HTTP {status} {self.code}: {self.message} (request_id={self.request_id})")


def _key():
    key = os.environ.get("VOYGR_API_KEY")
    if not key:
        raise RuntimeError("Set VOYGR_API_KEY in your environment")
    return key


def _request(method, path, body=None, headers=None):
    """The one place that touches the network. Tests replace this."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE_URL + path, data=data, method=method)
    req.add_header("X-API-Key", _key())
    req.add_header("Content-Type", "application/json")
    for name, value in (headers or {}).items():
        req.add_header(name, value)
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_S) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as err:
        try:
            parsed = json.loads(err.read())
        except ValueError:
            parsed = {}
        raise VoygrError(err.code, parsed, err.headers.get("Retry-After") if err.headers else None) from None


def enrich(place: dict) -> dict:
    """POST /v1/enrich for one place. `place` has `poi_name` and `attributes`."""
    return _request("POST", "/v1/enrich", place)


def validate(place: dict) -> dict:
    """POST /v1/validate for one place. Read result["operational_status"]["status"]."""
    return _request("POST", "/v1/validate", place)


def submit_enrich_job(places: list[dict], idempotency_key: str | None = None) -> str:
    """POST /v1/jobs/enrich. Each place needs `poi_name` and `attributes`. Returns batch_id."""
    headers = {"Idempotency-Key": idempotency_key} if idempotency_key else None
    return _request("POST", "/v1/jobs/enrich", {"pois": places}, headers)["batch_id"]


def wait_for_job(batch_id: str, timeout_s: int = 600) -> dict:
    """Poll GET /v1/jobs/{batch_id} with exponential backoff capped at 30 s.

    Returns the final status body (completed, failed or cancelled).
    Raises TimeoutError if the job is still queued or running after timeout_s seconds.
    """
    deadline = time.monotonic() + timeout_s
    delay = 2
    while True:
        job = _request("GET", f"/v1/jobs/{batch_id}")
        if job["status"] in TERMINAL:
            return job
        if time.monotonic() + delay > deadline:
            raise TimeoutError(f"job {batch_id} still {job['status']} after {timeout_s}s")
        time.sleep(delay)
        delay = min(delay * 2, 30)


def read_results(job: dict) -> list[dict]:
    """Download a completed job's gzipped JSONL, one result per input row, in input order."""
    rows = []
    for f in job["results"]["files"]:
        # The url is presigned: no API key header, and it expires in about 15 minutes.
        with urllib.request.urlopen(f["url"], timeout=REQUEST_TIMEOUT_S) as resp:
            rows += [json.loads(line) for line in gzip.decompress(resp.read()).splitlines() if line]
    return rows
```

Notes for the port:

- `wait_for_job` waits 2, 4, 8, 16, 30, 30, ... seconds. A job that fails returns its body (`status` `failed`, with `error` and `error_code`); check it before reading results. A timeout does not cancel the job: call `DELETE /v1/jobs/{batch_id}` if the user wants it stopped.
- Handle `VoygrError` where the code runs: branch on `err.status` and `err.code`, never on `message`. For 429, wait `err.retry_after` seconds (the `Retry-After` header, or `retry_after_seconds` for `BATCH_CONCURRENCY_LIMIT`) before retrying. The reference does not retry on its own, so the caller decides how much spend a retry may cause.
- Every attribute value can be null. Check `value` and `abstain_reason` before using it.

## test_voygr_client.py

The tests use `unittest.mock` to replace `_request` and `time.sleep`, so they need no key and no network.

```python
import io
import unittest
import urllib.error
from unittest import mock

import voygr_client as v


class TestClient(unittest.TestCase):
    def test_enrich_posts_the_place(self):
        place = {"poi_name": "Example Bakery", "attributes": ["phone"]}
        with mock.patch.object(v, "_request", return_value={"success": True}) as req:
            self.assertEqual(v.enrich(place), {"success": True})
        req.assert_called_once_with("POST", "/v1/enrich", place)

    def test_validate_posts_the_place(self):
        with mock.patch.object(v, "_request", return_value={"success": True}) as req:
            v.validate({"poi_name": "Example Bakery"})
        self.assertEqual(req.call_args.args[:2], ("POST", "/v1/validate"))

    def test_submit_sends_idempotency_key_and_returns_batch_id(self):
        with mock.patch.object(v, "_request", return_value={"batch_id": "b1"}) as req:
            self.assertEqual(v.submit_enrich_job([{"poi_name": "A", "attributes": ["phone"]}], "k1"), "b1")
        self.assertEqual(req.call_args.args[3], {"Idempotency-Key": "k1"})

    def test_wait_for_job_backs_off_then_returns(self):
        states = [{"status": "queued"}, {"status": "running"}, {"status": "completed"}]
        with mock.patch.object(v, "_request", side_effect=states), \
                mock.patch.object(v.time, "sleep") as sleep:
            self.assertEqual(v.wait_for_job("b1")["status"], "completed")
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [2, 4])

    def test_wait_for_job_caps_backoff_at_30_seconds(self):
        states = [{"status": "running"}] * 8 + [{"status": "completed"}]
        with mock.patch.object(v, "_request", side_effect=states), \
                mock.patch.object(v.time, "sleep") as sleep:
            v.wait_for_job("b1", timeout_s=10_000)
        self.assertEqual(max(c.args[0] for c in sleep.call_args_list), 30)

    def test_wait_for_job_raises_on_timeout(self):
        with mock.patch.object(v, "_request", return_value={"status": "running"}), \
                mock.patch.object(v.time, "sleep"):
            with self.assertRaises(TimeoutError):
                v.wait_for_job("b1", timeout_s=0)

    def test_error_body_becomes_voygr_error(self):
        err = v.VoygrError(402, {"code": "FREE_API_CREDITS_USED", "message": "m", "request_id": "r1"})
        self.assertEqual((err.status, err.code, err.request_id), (402, "FREE_API_CREDITS_USED", "r1"))

    def test_429_keeps_retry_after(self):
        body = io.BytesIO(b'{"code": "RATE_LIMIT_ERROR", "message": "m", "request_id": "r2"}')
        err = urllib.error.HTTPError(v.BASE_URL + "/v1/enrich", 429, "Too Many Requests",
                                     {"Retry-After": "7"}, body)
        with mock.patch.dict(v.os.environ, {"VOYGR_API_KEY": "test"}), \
                mock.patch.object(v.urllib.request, "urlopen", side_effect=err):
            with self.assertRaises(v.VoygrError) as caught:
                v.enrich({"poi_name": "A", "attributes": ["phone"]})
        self.assertEqual((caught.exception.status, caught.exception.retry_after), (429, 7.0))

    def test_retry_after_seconds_from_body(self):
        err = v.VoygrError(429, {"code": "BATCH_CONCURRENCY_LIMIT", "retry_after_seconds": 12})
        self.assertEqual(err.retry_after, 12.0)

    def test_missing_key_is_refused(self):
        with mock.patch.dict(v.os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError):
                v._key()
```

Run them with `python -m unittest`. Do not add a test that sets a real key or reaches the network.
