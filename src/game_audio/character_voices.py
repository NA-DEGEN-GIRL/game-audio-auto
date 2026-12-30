"""Local registry of character voices, and Gemini voices with their receipts and observed expiry."""

import base64
import hashlib
import io
import json
import os
import re
import uuid
import wave
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from filelock import FileLock
from pydantic import Field, field_validator, model_validator

from .config import gemini_credential, load_settings
from .elevenlabs import UnknownSubmission
from .gemini import Gemini, GeminiRejected
from .models import StrictModel
from .storage import digest, now, read_json, write_json


def portable_name(value):
    if re.fullmatch(r"(?i:con|prn|aux|nul|com[1-9]|lpt[1-9])", value):
        raise ValueError("Choose a character name that is a portable folder name")
    return value


class VoiceDesignRequest(StrictModel):
    name: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,79}$")
    display_name: str = Field(min_length=1, max_length=160)
    prompt: str = Field(min_length=1, max_length=2000)
    # A design defaults to ko-KR; a remix keeps its base voice's language unless this names another.
    language_code: str | None = Field(None, pattern=r"^[a-zA-Z]{2,3}(?:-[a-zA-Z0-9]{2,8})*$")
    gender: Literal["male", "female", "neutral"] | None = None
    model: Literal["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"] = "gemini-3.8-flash-tts"
    # Remix: a prebuilt or stored voice ID. prompt then describes only what changes; the base stays as it is.
    base_voice: str | None = Field(None, pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,159}$")

    _name = field_validator("name")(portable_name)

    @model_validator(mode="after")
    def design_language(self):
        if self.base_voice is None and self.language_code is None:
            self.language_code = "ko-KR"
        return self


def _eleven(raw):
    """The ElevenLabs module for its requests, None for Gemini's. Saved Gemini requests name only their model."""
    provider = raw.get("provider") or ("gemini" if str(raw.get("model")).startswith("gemini-") else None)
    if provider == "gemini":
        return None
    if provider != "elevenlabs":
        raise ValueError('Set "provider": "elevenlabs", the default for speech, or "gemini" in the voice request')
    from . import elevenlabs_voices
    return elevenlabs_voices


def _spec(raw):
    raw = {key: value for key, value in raw.items() if key != "provider"}
    spec = VoiceDesignRequest.model_validate(raw).model_dump()
    if spec["base_voice"] is None:  # Keeps the saved hash of designs made before remixing existed.
        del spec["base_voice"]
    return spec


RENEWAL = ("Google moves the expiry to one year after each synthesis or remix that uses the voice; "
           "an unused voice is deleted and cannot be rebuilt from its samples")


def spec_hash(spec):
    return hashlib.sha256(json.dumps(spec, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def voice_directory(root, name):
    base = (root / ".assets/voices").resolve()
    directory = (base / name).resolve()
    if directory.parent != base:
        raise ValueError("Character voice path must stay inside the local voice registry")
    return directory


def voice_lock(root, name):
    lock = root / ".runtime/locks" / ("voice-" + name + ".lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    return FileLock(str(lock), timeout=0)


def voice_choice(directory, voice_id):
    """The latest decision about a stored voice. Without one nobody has decided; that is not a rejection."""
    path = directory / "choice.json"
    try:
        saved = read_json(path) if path.is_file() else {}
        if saved.get("voice_id") == voice_id:
            return {key: saved[key] for key in ("status", "by", "reason", "decided_at")}
    except (AttributeError, KeyError, ValueError):  # Edited by hand. The voice itself is still good for lines.
        return {"status": "unreadable", "file": str(path)}
    return {"status": "undecided"}


def decide_voice(root: Path, name: str, status: str, by: str, reason: str):
    """Record who chose or refused a stored voice and why, beside its unchanged manifest."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", name):
        raise ValueError("Use the name of the voice request, for example smith-v1")
    if not reason.strip():
        raise ValueError("Give the reason for this decision")
    directory = voice_directory(root, name)
    with voice_lock(root, name):
        if not (directory / "manifest.json").is_file():
            raise ValueError("No stored voice with this name; an ElevenLabs preview is stored with voice-keep first")
        profile = show_voice(root, name)
        if profile["choice"]["status"] == "unreadable":
            raise ValueError("The earlier decision cannot be read; repair or move aside " + profile["choice"]["file"])
        decision = {"status": status, "by": by, "reason": reason.strip()}
        if decision.items() <= profile["choice"].items():
            return profile
        path = directory / "choice.json"
        history = []
        if path.is_file():
            earlier = read_json(path)
            history = [*earlier.pop("history", []), earlier]
        write_json(path, {"voice_id": profile["voice_id"], **decision, "decided_at": now(), "history": history})
        return show_voice(root, name)


def _expiry(value):
    try:
        expiry = datetime.fromisoformat(value)
        if expiry.tzinfo is None:
            raise ValueError
    except (AttributeError, TypeError, ValueError):
        raise ValueError("Voice response has no valid server expire_time; "
                         "reconcile the saved response") from None
    return expiry <= datetime.now(UTC)


def check_request(directory, spec):
    path = directory / "request.json"
    if path.exists():
        saved = read_json(path)
        if saved.get("request") != spec or saved.get("sha256") != spec_hash(spec):
            raise ValueError("This character name already has a different design; use a new name")
    elif directory.exists() and any(directory.iterdir()):
        raise ValueError("Character directory has no valid request; reconcile existing files first")


def _payload(spec):
    voice = {"model": spec["model"], "type": "prompted", "display_name": spec["display_name"],
             "prompted": {"input": spec["prompt"]}}
    if spec.get("base_voice"):
        voice["prompted"]["base_voice"] = spec["base_voice"]
    if spec["language_code"]:
        voice["language_code"] = spec["language_code"]
    if spec["gender"]:
        voice["gender"] = spec["gender"]
    return {"store": True, "voice": voice}


def _model_code(value):
    return value.removeprefix("models/") if isinstance(value, str) else None


def plan_voice(root: Path, raw_spec: dict):
    """Validate a design and inspect local readiness without sending any requests."""
    if other := _eleven(raw_spec):
        return other.plan_voice(root, raw_spec)
    spec = _spec(raw_spec)
    directory = voice_directory(root, spec["name"])
    check_request(directory, spec)
    blockers = []
    state = "new"
    remote_calls = 1
    if (directory / "manifest.json").is_file():
        summary = show_voice(root, str(directory / "manifest.json"))
        state, remote_calls = "archived", 0
        if summary["expired"]:
            blockers.append("The last known expiry has passed; read the current one with "
                            f"gemini-voice {summary['voice_id']}")
    elif (directory / "response.json").is_file():
        state, remote_calls = "archive_pending", 0
    elif (directory / "remote.json").exists():
        state, remote_calls = "needs_reconciliation", 0
        blockers.append("A previous voice creation attempt exists; reconcile it without another POST")
    if remote_calls:
        settings = load_settings(root)
        if settings.mode == "only_local":
            blockers.append("Only-local mode blocks Gemini voice design")
        if not gemini_credential(root, settings)[0]:
            blockers.append("Set GEMINI_API_KEY or the configured private Gemini key file")
    return {"name": spec["name"], "provider": "gemini", "model": spec["model"], "state": state,
            "operation": "remix" if spec.get("base_voice") else "design", "base_voice": spec.get("base_voice"),
            "manifest": str(directory / "manifest.json"), "remote_calls": remote_calls,
            "automatic_paid_retries": 0, "ready": not blockers, "blockers": blockers,
            "renewal": RENEWAL}


def _archive_response(root, directory, spec):
    response_path = directory / "response.json"
    response = read_json(response_path)
    receipt = read_json(directory / "remote.json")
    if receipt.get("request_sha256") != spec_hash(spec):
        raise ValueError("Voice receipt does not match the saved design")
    if receipt.get("response_sha256") and digest(response_path) != receipt["response_sha256"]:
        raise ValueError("Saved voice response changed; reconcile without another POST")
    voice_id = response.get("id", "")
    if not isinstance(voice_id, str) or not re.fullmatch(r"voice_[A-Za-z0-9_-]+", voice_id):
        raise ValueError("Saved voice response has no valid stored voice ID")
    if response.get("type") not in (None, "prompted") or _model_code(response.get("model")) != spec["model"]:
        raise ValueError("Saved voice response differs from the requested type or model")
    _expiry(response.get("expire_time"))
    sample = response.get("sample_audio") or {}
    try:
        if sample.get("mime_type") != "audio/wav":
            raise ValueError
        data = base64.b64decode(sample["data"], validate=True)
        with wave.open(io.BytesIO(data), "rb") as wav:
            frames, rate, channels = wav.getnframes(), wav.getframerate(), wav.getnchannels()
            expected_bytes = frames * channels * wav.getsampwidth()
            if frames <= 0 or rate <= 0 or len(wav.readframes(frames)) != expected_bytes:
                raise ValueError
    except (KeyError, TypeError, ValueError, wave.Error, EOFError):
        raise ValueError("Saved voice response has no complete valid WAV preview; reconcile it") from None
    sample_path = directory / "sample.wav"
    expected = hashlib.sha256(data).hexdigest()
    if sample_path.exists():
        if digest(sample_path) != expected:
            raise ValueError("Saved voice preview changed; refusing to overwrite it")
    else:
        temporary = directory / ("sample." + uuid.uuid4().hex + ".tmp")
        temporary.write_bytes(data)
        os.replace(temporary, sample_path)
    manifest = {
        "schema_version": 1, "name": spec["name"], "provider": "gemini", "type": "prompted",
        "voice_id": voice_id, "model": spec["model"], "response_model": response["model"],
        "expire_time": response["expire_time"],
        "display_name": response.get("display_name", spec["display_name"]),
        "language_code": response.get("language_code", spec["language_code"]),
        "request": spec, "request_sha256": spec_hash(spec),
        "response": {"file": "response.json", "sha256": digest(response_path)},
        "sample_audio": {"file": "sample.wav", "sha256": expected, "mime_type": "audio/wav",
                         "sample_rate": rate, "channels": channels, "frames": frames,
                         "duration_seconds": frames / rate},
        "usage": response.get("usage"), "archived_at": now(), "listening": "unreviewed",
        "renewal": RENEWAL,
    }
    write_json(directory / "manifest.json", manifest)
    receipt.update(state="archived", voice_id=voice_id, expire_time=response["expire_time"],
                   response_sha256=digest(response_path), completed_at=now())
    write_json(directory / "remote.json", receipt)
    return show_voice(root, str(directory / "manifest.json"))


def create_voice(root: Path, raw_spec: dict):
    """Create once, or finish archiving an already saved remote response after a crash."""
    if other := _eleven(raw_spec):
        return other.create_voice(root, raw_spec)
    spec = _spec(raw_spec)
    directory = voice_directory(root, spec["name"])
    with voice_lock(root, spec["name"]):
        check_request(directory, spec)
        if (directory / "manifest.json").exists():
            return show_voice(root, str(directory / "manifest.json"))
        if (directory / "response.json").exists():
            return _archive_response(root, directory, spec)
        if (directory / "remote.json").exists():
            raise UnknownSubmission("A previous voice creation attempt exists; "
                                    "reconcile it without another POST")
        planned = plan_voice(root, spec)
        if not planned["ready"]:
            raise ValueError("; ".join(planned["blockers"]))
        client = Gemini(root, load_settings(root))
        try:
            directory.mkdir(parents=True, exist_ok=True)
            write_json(directory / "request.json", {"request": spec, "sha256": spec_hash(spec)})
            receipt = {"state": "submitting", "provider": "gemini", "started_at": now(),
                       "endpoint": "/v1beta/voices",
                       "request_sha256": spec_hash(spec), "request": _payload(spec)}
            write_json(directory / "remote.json", receipt)
            try:
                response = client.request_json("POST", "/v1beta/voices", _payload(spec))
            except GeminiRejected as error:
                receipt.update(state="rejected", **getattr(client, "last_response_metadata", {}))
                receipt["http_status"] = error.status_code
                write_json(directory / "remote.json", receipt)
                raise ValueError(f"Gemini voice creation rejected with HTTP {error.status_code}; "
                                 "no retry sent") from None
            except (UnknownSubmission, OSError) as error:
                receipt.update(state="unknown", failure_type=type(error).__name__,
                               **getattr(client, "last_response_metadata", {}))
                write_json(directory / "remote.json", receipt)
                raise UnknownSubmission("Voice creation outcome is uncertain; "
                                        "reconcile the saved receipt") from None
            write_json(directory / "response.json", response)
            receipt.update(state="response_received", response_sha256=digest(directory / "response.json"),
                           **getattr(client, "last_response_metadata", {}))
            write_json(directory / "remote.json", receipt)
        finally:
            client.close()
        return _archive_response(root, directory, spec)


def show_voice(root: Path, name_or_path: str):
    """Return verified local metadata, never raw response audio or credentials."""
    if re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", name_or_path):
        directory = voice_directory(root, name_or_path)
    else:
        path = Path(name_or_path)
        path = (path if path.is_absolute() else root / path).resolve()
        directory = path if path.is_dir() else path.parent
        if not path.is_dir() and path.name != "manifest.json":
            raise ValueError("Use a character name or its manifest.json path")
        if directory != voice_directory(root, directory.name):
            raise ValueError("Voice profile must belong to this project's local registry")
    request = directory / "request.json"
    if request.is_file() and (other := _eleven(read_json(request).get("request") or {})):
        return other.show_voice(root, directory)
    manifest_path = directory / "manifest.json"
    if not manifest_path.is_file() and (directory / "remote.json").is_file():
        return _unfinished(directory)
    manifest = read_json(manifest_path)
    spec = _spec(manifest["request"])
    check_request(directory, spec)
    if (manifest.get("name") != directory.name or manifest.get("model") != spec["model"]
            or manifest.get("request_sha256") != spec_hash(spec)):
        raise ValueError("Voice profile request identity changed")
    response_path = directory / "response.json"
    sample_path = directory / "sample.wav"
    if digest(response_path) != manifest["response"]["sha256"]:
        raise ValueError("Saved voice response changed")
    response = read_json(response_path)
    if (_model_code(response.get("model")) != manifest["model"]
            or response.get("model") != manifest.get("response_model", manifest["model"])):
        raise ValueError("Voice profile model differs from its saved provider response")
    for key, value in (("id", manifest["voice_id"]), ("expire_time", manifest["expire_time"])):
        if response.get(key) != value:
            raise ValueError("Voice profile differs from its saved provider response")
    if digest(sample_path) != manifest["sample_audio"]["sha256"]:
        raise ValueError("Saved voice preview changed")
    seen = _last_seen_expiry(directory, manifest)
    return {"name": manifest["name"], "provider": "gemini", "voice_id": manifest["voice_id"],
            "model": manifest["model"], "response_model": manifest.get("response_model", manifest["model"]),
            "manifest": str(manifest_path), "sha256": digest(manifest_path),
            "expire_time": seen["expire_time"], "expire_time_checked_at": seen["checked_at"],
            "expired": _expiry(seen["expire_time"]),
            "sample_audio": {**manifest["sample_audio"], "path": str(sample_path)},
            "choice": voice_choice(directory, manifest["voice_id"]), "renewal": RENEWAL}


def _unfinished(directory):
    """What a Gemini design that never became a local voice left behind, and what to do about it."""
    receipt = read_json(directory / "remote.json")
    status = receipt.get("http_status")
    if (directory / "response.json").is_file():
        state, advice = "archive_pending", "The voice exists. Run voice-create again with the same file; nothing is sent."
    elif receipt["state"] == "rejected" and status and status < 500:
        state, advice = "rejected", ("Google refused this design and stored nothing. Correct the description or the "
                                     "access and send it under a new name.")
    else:
        state, advice = "unknown", ("The outcome is unclear. Look for this display name in gemini-voices before "
                                    "sending the design under a new name.")
    return {"name": directory.name, "provider": "gemini", "state": state,
            "display_name": receipt.get("request", {}).get("voice", {}).get("display_name"),
            "unresolved": {"advice": advice, **{key: receipt.get(key) for key in (
                "started_at", "http_status", "failure_type")}}}


def _last_seen_expiry(directory, manifest):
    """The creation response only holds the earliest expiry; every later use moves it."""
    path = directory / "expiry.json"
    if path.is_file():
        seen = read_json(path)
        if seen.get("voice_id") == manifest["voice_id"]:
            return seen
    return {"expire_time": manifest["expire_time"], "checked_at": manifest["archived_at"]}


def _local_manifest(root, voice_id):
    for path in (root / ".assets/voices").glob("*/manifest.json"):
        if read_json(path).get("voice_id") == voice_id:
            return path
    return None


def record_expiry(root: Path, voice_id: str, expire_time):
    """Keep an expiry just read from Google beside the unchanged creation record. External IDs return None."""
    path = _local_manifest(root, voice_id)
    if not path or not expire_time:
        return None
    _expiry(expire_time)
    write_json(path.parent / "expiry.json", {"voice_id": voice_id, "expire_time": expire_time, "checked_at": now()})
    return show_voice(root, str(path))


def voice_for_synthesis(root: Path, voice_id: str):
    """Bind locally registered identity to generation; external IDs return None.

    A job needs just the stored voice, not its previews or the decision about it, which may change later.
    """
    profile = _usable_voice(root, voice_id)
    return profile and {key: value for key, value in profile.items() if key not in ("previews", "choice")}


def _usable_voice(root, voice_id):
    """Google is asked, read-only, only once the last known expiry has passed."""
    path = _local_manifest(root, voice_id)
    if not path:
        return None
    profile = show_voice(root, str(path))
    if not profile.get("expired"):  # ElevenLabs voices have no expiry.
        return profile
    settings = load_settings(root)
    if settings.mode == "only_local" or not gemini_credential(root, settings)[0]:
        raise ValueError("The last known expiry of this character voice has passed and Google cannot be asked "
                         "for the current one here; set the Gemini key, then run gemini-voice " + voice_id)
    client = Gemini(root, settings)
    try:
        current = client.voice(voice_id)
    except GeminiRejected as error:
        if error.status_code == 404:
            raise ValueError("The selected character voice has expired and Google deleted it; "
                             "automatic recreation is unsupported") from None
        raise
    finally:
        client.close()
    if not current.get("expire_time"):
        raise ValueError("Google still lists this character voice but reports no expiry for it; "
                         "check it with gemini-voice " + voice_id)
    profile = record_expiry(root, voice_id, current["expire_time"])
    if profile["expired"]:
        raise ValueError("The selected character voice has expired; automatic recreation is unsupported")
    return profile
