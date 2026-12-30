"""Durable, bounded retries for explicit transient HTTP failures, never lost responses."""

import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

from .storage import now, write_json

TRANSIENT_STATUS = {429, 500, 502, 503, 504}
RATE_CODES = {"rate_limit_exceeded", "too_many_requests", "concurrent_limit_exceeded",
              "too_many_concurrent_requests", "system_busy", "resource_exhausted"}


def error_code(response):
    """Keep only recognized codes, never a provider message that could echo credentials."""
    try:
        data = response.json()
        detail = data.get("error", data.get("detail", {})) if isinstance(data, dict) else {}
        if not isinstance(detail, dict):
            return None
        code = detail.get("code") or detail.get("status")
        if isinstance(code, str):
            code = code.lower()
            allowed = RATE_CODES | {"quota_exceeded", "payment_required", "api_error",
                                    "internal", "internal_error", "service_unavailable", "unavailable",
                                    "deadline_exceeded"}
            return code if code in allowed else "other"
    except ValueError:
        pass
    return None


def transient(status, code=None):
    if code in ("quota_exceeded", "payment_required"):
        return False
    return status in TRANSIENT_STATUS and (status != 429 or code is None or code in RATE_CODES)


def retryable(record):
    # Also recognize old receipts that called explicit HTTP 500/503 responses "unknown".
    return (record.get("state") in ("retryable_failure", "rejected", "unknown")
            and not record.get("failure_type")
            and transient(record.get("http_status"), record.get("error_code")))


def retry_limit(record, requested_retries=2):
    return min(record.get("max_attempts", 1 + requested_retries), 1 + requested_retries)


def require_retry_budget(record, requested_retries=2):
    if record.get("remote_posts", 1) >= retry_limit(record, requested_retries):
        raise ValueError(f"Transient HTTP {record.get('http_status')} persisted after "
                         f"{record.get('remote_posts', 1)} attempts; retry limit reached for this take")


def retry_after_seconds(value):
    try:
        return max(0, int(value))
    except (ValueError, TypeError):
        try:
            return max(0, parsedate_to_datetime(value).timestamp() - time.time())
        except (ValueError, TypeError, OverflowError):
            return 0


def finish_attempt(receipt, record, state, **metadata):
    record.update(state=state, **metadata)
    if record.get("attempts"):
        record["attempts"][-1].update(state=state, finished_at=now(), **metadata)
    if state == "retryable_failure":
        delay = max(2 ** record["remote_posts"], retry_after_seconds(metadata.get("retry_after")))
        record["retry_not_before"] = datetime.fromtimestamp(time.time() + delay, UTC).isoformat()
    write_json(receipt, record)


def begin_attempt(receipt, record, requested_retries=2):
    count = record.get("remote_posts", 0)
    if count:
        if not retryable(record):
            raise ValueError("Only a recorded transient HTTP failure can be retried")
        require_retry_budget(record, requested_retries)
        if not record.get("attempts"):
            record["attempts"] = [{k: v for k, v in record.items()
                                   if k not in ("request", "character_voice", "attempts")}]
        # A legacy failed receipt gets the same bounded backoff on its first resume.
        if not record.get("retry_not_before"):
            delay = max(2 ** count, retry_after_seconds(record.get("retry_after")))
            record["retry_not_before"] = datetime.fromtimestamp(time.time() + delay, UTC).isoformat()
            write_json(receipt, record)
        wait = max(0, datetime.fromisoformat(record["retry_not_before"]).timestamp() - time.time())
        if wait > 60:
            raise ValueError("Provider requested a longer cooldown; resume this same job after "
                             + record["retry_not_before"] + "; retry budget is preserved")
        if wait:
            time.sleep(wait)
    for key in ("http_status", "headers", "error_code", "retry_after", "retry_not_before", "failure_type",
                "request-id", "x-request-id", "history-item-id", "song-id", "character-cost"):
        record.pop(key, None)
    record.update(state="submitting", remote_posts=count + 1,
                  max_attempts=retry_limit(record, requested_retries))
    record.setdefault("attempts", []).append({"attempt": count + 1, "state": "submitting", "started_at": now()})
    write_json(receipt, record)  # Count before POST: a crash cannot reset the retry budget.
