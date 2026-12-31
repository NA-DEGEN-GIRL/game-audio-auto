import math
import time
from pathlib import Path
from urllib.parse import quote

import httpx

from .config import credential
from .models import GenerateRequest, Settings
from .remote_retries import (
    begin_attempt,
    error_code,
    finish_attempt,
    retry_after_seconds,
    retryable,
    transient,
)
from .storage import digest, now, read_json, write_json

API = "https://api.elevenlabs.io"
LIBRARY_PAGES = 6
READS = 5  # Tries for a request that only reads. It costs nothing, and a series of jobs can meet the rate limit here.


class UnknownSubmission(RuntimeError):
    """A paid operation may have run. Never automatically repeat the POST."""


def keep_to_limit(request: GenerateRequest, selected: dict, take: Path):
    """Stop before an attempt that could pass max_credits. An attempt without a bill counts as fully billed."""
    if request.max_credits is None:
        return
    each = math.ceil(selected["estimated_credits"] / selected["variants"])
    spent = sum(float(attempt.get("character-cost", each)) for path in take.parent.glob("take-*/remote.json")
                for attempt in read_json(path).get("attempts", []))
    if spent + each > request.max_credits:
        raise ValueError(f"Another attempt could pass max_credits: up to {spent:.0f} of {request.max_credits} credits "
                         f"are used and one attempt takes about {each}. Finished takes are kept")


class ElevenLabs:
    def __init__(self, root: Path, settings: Settings, transport=None):
        key, _ = credential(root, settings)
        if not key:
            raise ValueError("ElevenLabs API key is missing; set ELEVENLABS_API_KEY or the configured key file")
        self.settings = settings
        self.client = httpx.Client(base_url=API, headers={"xi-api-key": key},
                                   timeout=httpx.Timeout(600, connect=20), transport=transport,
                                   follow_redirects=False)

    def close(self):
        self.client.close()

    def get(self, endpoint, params=None):
        for attempt in range(1, READS + 1):
            response = self.client.get(endpoint, params=params)
            wait = max(2 ** attempt, retry_after_seconds(response.headers.get("retry-after")))
            if attempt == READS or wait > 60 or not transient(response.status_code, error_code(response)):
                break
            time.sleep(wait)
        if response.status_code != 200:
            raise ValueError(f"ElevenLabs read-only request returned HTTP {response.status_code}")
        return response.json()

    def account(self):
        data = self.get("/v1/user/subscription")
        # Intentionally exclude invoices, payment details and account identity.
        fields = ("tier", "status", "character_count", "character_limit", "next_character_count_reset_unix",
                  "voice_slots_used", "voice_limit")
        result = {key: data.get(key) for key in fields}
        used, limit = data.get("character_count"), data.get("character_limit")
        result["credits_remaining"] = max(0, limit - used) if isinstance(used, int) and isinstance(limit, int) else None
        return result

    def voices(self, page_token=None):
        params = {"page_size": 100}
        if page_token:
            params["next_page_token"] = page_token
        data = self.get("/v2/voices", params)
        return {"voices": [{k: v.get(k) for k in ("voice_id", "name", "category", "labels")}
                            for v in data.get("voices", [])],
                "has_more": data.get("has_more", False), "next_page_token": data.get("next_page_token")}

    def library(self, locale, first_page=0, custom_rates=False, **filters):
        """Native speakers in the public voice library.

        The service also returns foreign voices that merely support the language, mixed in as soon as a filter is
        set, and counts them in its total. Read several pages and keep only the speakers of this locale.
        """
        params = {"page_size": 100, "locale": locale, "include_custom_rates": custom_rates,
                  **{key: value for key, value in filters.items() if value}}
        fields = ("voice_id", "name", "category", "locale", "accent", "gender", "age", "descriptive", "use_case",
                  "description", "preview_url", "notice_period", "rate", "usage_character_count_1y")
        voices, more = [], True
        for page in range(first_page, first_page + LIBRARY_PAGES):
            data = self.get("/v1/shared-voices", {**params, "page": page})
            voices += [{k: v.get(k) for k in fields} for v in data.get("voices", []) if v.get("locale") == locale]
            more = data.get("has_more", False)
            if not more or len(voices) >= 100:
                break
            time.sleep(1)  # Faster paging was answered with HTTP 429.
        return {"voices": voices, "next_page": page + 1 if more else None}

    def history(self, start_after=None):
        params = {"page_size": 30}
        if start_after:
            params["start_after_history_item_id"] = start_after
        data = self.get("/v1/history", params)
        fields = ("history_item_id", "request_id", "date_unix", "voice_name", "model_id", "text")
        return {"history": [{k: item.get(k) for k in fields} for item in data.get("history", [])],
                "has_more": data.get("has_more", False)}

    def generate(self, request: GenerateRequest, selected: dict, take: Path, output_format: str):
        receipt = take / "remote.json"
        previous = None
        if receipt.exists():
            previous = read_json(receipt)
            if previous.get("state") == "downloaded":
                raw = take / previous["file"]
                if not raw.is_file() or digest(raw) != previous["sha256"]:
                    raise ValueError("Saved provider output is missing or changed; reconcile, do not regenerate")
                return raw, previous
            if not retryable(previous) or any((take / name).exists() for name in ("provider.partial", "provider.mp3")):
                raise UnknownSubmission("A previous paid attempt exists. Inspect remote.json and history; "
                                        "recover its audio instead of submitting again")
        if self.settings.mode == "only_local":
            raise ValueError("Only-local mode blocks ElevenLabs generation")
        model = selected["model"]
        if request.kind in ("sfx", "ambience"):
            endpoint = "/v1/sound-generation"
            body = {"text": request.prompt, "model_id": model, "duration_seconds": request.duration_seconds,
                    "loop": request.playback.intent == "loop", "prompt_influence": request.prompt_influence}
        elif request.kind == "dialogue":
            endpoint = "/v1/text-to-speech/" + quote(request.voice_id, safe="")
            body = {"text": request.prompt, "model_id": model, "seed": request.seed}
            if model != "eleven_multilingual_v2":
                body["language_code"] = request.language
            settings = {"stability": request.stability, "similarity_boost": request.similarity}
            if settings := {key: value for key, value in settings.items() if value is not None}:
                body["voice_settings"] = settings
        else:
            endpoint = "/v1/music"
            body = {"prompt": request.prompt, "model_id": model,
                    "music_length_ms": round(request.duration_seconds * 1000),
                    "force_instrumental": request.instrumental}
            # The prompt endpoint does not accept seed, including when our local spec records one.
            output_format = "auto"
        if output_format != "auto" and not output_format.startswith("mp3_"):
            raise ValueError("Initial ElevenLabs adapter supports MP3 source formats; WAV masters are decoded locally")
        record = {"state": "submitting", "provider": "elevenlabs", "started_at": now(), "endpoint": endpoint,
                  "model": model, "output_format": output_format, "request": body,
                  "seed_sent": request.kind == "dialogue", "remote_posts": 0}
        if previous is not None:
            if any(previous.get(key) != record[key] for key in ("endpoint", "model", "output_format", "request")):
                raise ValueError("Saved ElevenLabs request differs; a retry must preserve the exact request")
            record = previous
            record.setdefault("remote_posts", 1)
        temporary = take / "provider.partial"
        while True:
            keep_to_limit(request, selected, take)
            begin_attempt(receipt, record, request.max_retries)
            try:
                with self.client.stream("POST", endpoint, json=body,
                                        params={"output_format": output_format}) as response:
                    metadata = {"http_status": response.status_code}
                    for header in ("request-id", "x-request-id", "history-item-id", "song-id", "character-cost"):
                        if response.headers.get(header):
                            metadata[header] = response.headers[header]
                    if response.status_code != 200:
                        response.read()
                        code = error_code(response)
                        state = "retryable_failure" if transient(response.status_code, code) else "rejected"
                        finish_attempt(receipt, record, state, error_code=code,
                                       retry_after=response.headers.get("retry-after"), **metadata)
                        if state == "retryable_failure":
                            continue
                        raise ValueError(f"ElevenLabs generation failed with HTTP {response.status_code}")
                    finish_attempt(receipt, record, "receiving",
                                   content_type=response.headers.get("content-type", ""), **metadata)
                    with temporary.open("wb") as f:
                        for chunk in response.iter_bytes():
                            f.write(chunk)
                if not temporary.stat().st_size:
                    finish_attempt(receipt, record, "unknown", failure_type="EmptyStream")
                    raise UnknownSubmission("ElevenLabs returned an empty stream; reconcile this attempt")
                raw = take / "provider.mp3"
                temporary.replace(raw)
                finish_attempt(receipt, record, "downloaded", file=raw.name, sha256=digest(raw), completed_at=now())
                return raw, record
            except (httpx.HTTPError, OSError) as error:
                finish_attempt(receipt, record, "unknown", failure_type=type(error).__name__)
                raise UnknownSubmission("Provider submission/download outcome is uncertain; "
                                        "reconcile the saved attempt before retrying") from None

    def recover_history(self, take: Path, history_id: str):
        receipt = take / "remote.json"
        record = read_json(receipt)
        if record.get("state") == "downloaded":
            raise ValueError("This take already has a downloaded output")
        if record.get("endpoint") == "/v1/music":
            raise ValueError("Music recovery uses the saved song ID/provider UI; import verified existing audio")
        metadata = self.get("/v1/history/" + quote(history_id, safe=""))
        known_history = record.get("history-item-id")
        known_request = record.get("request-id") or record.get("x-request-id")
        if known_history:
            if known_history != history_id:
                raise ValueError("History ID differs from the saved receipt")
        elif known_request:
            if metadata.get("request_id") != known_request:
                raise ValueError("History request ID does not match the saved receipt")
        else:
            raise ValueError("No provider ID was captured; reconcile manually and import verified existing audio")
        original = record.get("request", {})
        if metadata.get("text") != original.get("text") or metadata.get("model_id") != record.get("model"):
            raise ValueError("History item does not match the saved text/model; reconcile manually")
        if record.get("endpoint", "").startswith("/v1/text-to-speech/") and (
            quote(str(metadata.get("voice_id", "")), safe="") != record["endpoint"].rsplit("/", 1)[-1]
        ):
            raise ValueError("History voice does not match the saved request")
        response = self.client.get("/v1/history/" + quote(history_id, safe="") + "/audio")
        if response.status_code != 200 or not response.content:
            raise ValueError(f"History audio download failed with HTTP {response.status_code}")
        raw = take / "provider.mp3"
        if raw.exists():
            raise ValueError("An existing raw file must be reconciled without overwriting it")
        raw.write_bytes(response.content)
        record.update(state="downloaded", file=raw.name, sha256=digest(raw),
                      recovered_history_item_id=history_id, completed_at=now())
        write_json(receipt, record)
        return {"recovered": str(raw), "remote_posts": 0}
