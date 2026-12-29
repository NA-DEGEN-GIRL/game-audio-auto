"""ElevenLabs character voices: previews from a description or another voice first, then one is kept."""

import base64
import binascii
import os
import re
from pathlib import Path
from typing import Literal

import httpx
from filelock import FileLock
from pydantic import Field, field_validator, model_validator

from .character_voices import check_request, portable_name, spec_hash, voice_directory
from .config import credential, load_settings
from .elevenlabs import ElevenLabs, UnknownSubmission
from .models import StrictModel
from .remote_retries import error_code
from .storage import digest, now, read_json, write_json

PREVIEWS, KEEP = "remote.json", "keep.json"
NAME = r"^[a-z0-9][a-z0-9_-]{0,79}$"
UNKNOWN = {
    PREVIEWS: "The preview request has no confirmed answer. Its previews cannot be fetched again and may have been "
              "billed: compare the credits with account, and ask the user before sending it under another name",
    KEEP: "Storing the voice has no confirmed answer. Run voice-keep again with the same preview: it looks for the "
          "voice in the account first and sends again only if it is not there",
}


class ElevenVoiceRequest(StrictModel):
    provider: Literal["elevenlabs"]
    name: str = Field(pattern=NAME)
    display_name: str = Field(min_length=1, max_length=100)
    # A design describes the whole voice, a remix only what changes.
    prompt: str = Field(min_length=20, max_length=1000)
    # Spoken in the previews and billed once for all of them. Write it in the character's language and manner.
    preview_text: str = Field(min_length=100, max_length=1000)
    base_voice: str | None = Field(None, pattern=r"^[A-Za-z0-9]{1,64}$")
    prompt_strength: float | None = Field(None, ge=0, le=1)
    model: Literal["eleven_ttv_v4"] = "eleven_ttv_v4"

    _name = field_validator("name")(portable_name)

    @model_validator(mode="after")
    def strength_needs_a_base(self):
        if self.prompt_strength is not None and not self.base_voice:
            raise ValueError("prompt_strength applies only to a remix with base_voice")
        return self


def _spec(raw):
    return ElevenVoiceRequest.model_validate(raw).model_dump()


def _answer(directory, name):
    return directory / name.replace(".json", "-response.json")


def _receipt(directory, name):
    """The saved attempt. A saved answer proves it succeeded, also when the run stopped before saying so here."""
    if not (directory / name).is_file():
        return None
    record = read_json(directory / name)
    if record["state"] in ("submitting", "unknown") and _answer(directory, name).is_file():
        record.update(state="received", response_sha256=digest(_answer(directory, name)))
    return record


def _settle(directory):
    """Write a success read from a saved answer into the receipt, so that later changes to the answer are noticed."""
    for name in (PREVIEWS, KEEP):
        record = _receipt(directory, name)
        if record and record != read_json(directory / name):
            write_json(directory / name, record)


def _state(directory):
    if (directory / "manifest.json").is_file():
        return "archived"
    for name, received, unknown in ((KEEP, "archive_pending", "keep_unknown"),
                                    (PREVIEWS, "choose_preview", "previews_unknown")):
        record = _receipt(directory, name)
        if record and record["state"] != "rejected":
            return received if record["state"] == "received" else unknown
    return "new"


def plan_voice(root: Path, raw_spec: dict):
    spec = _spec(raw_spec)
    directory = voice_directory(root, spec["name"])
    check_request(directory, spec)
    state, blockers = _state(directory), []
    if state in ("previews_unknown", "keep_unknown"):
        blockers.append(UNKNOWN[PREVIEWS if state == "previews_unknown" else KEEP])
    if state == "new":
        settings = load_settings(root)
        if settings.mode == "only_local":
            blockers.append("Only-local mode blocks ElevenLabs voice design")
        if not credential(root, settings)[0]:
            blockers.append("Set ELEVENLABS_API_KEY or the configured ElevenLabs key file")
        if not settings.elevenlabs_output_format.startswith("mp3_"):
            blockers.append("Previews are saved as MP3; set elevenlabs_output_format to an mp3_ format")
    return {"name": spec["name"], "provider": "elevenlabs", "model": spec["model"], "state": state,
            "operation": "remix" if spec["base_voice"] else "design", "base_voice": spec["base_voice"],
            "remote_calls": int(state == "new"), "automatic_paid_retries": 0,
            "estimated_credits": len(spec["preview_text"]) if state == "new" else 0,
            "next": f"voice-create makes the previews; then voice-keep {spec['name']} --preview N stores one voice",
            "ready": not blockers, "blockers": blockers}


def _post(client, directory, name, endpoint, body, params=None):
    """Send once, with the attempt saved first. Only a clear refusal (HTTP 4xx) may be sent again."""
    path = directory / name
    previous = _receipt(directory, name)
    if previous and previous["state"] != "rejected":
        raise UnknownSubmission(UNKNOWN[name])
    record = {"state": "submitting", "provider": "elevenlabs", "started_at": now(), "endpoint": endpoint,
              "request": body, "earlier_attempts": []}
    if previous:
        record["earlier_attempts"] = [*previous.pop("earlier_attempts"), previous]
    write_json(path, record)
    try:
        response = client.client.post(endpoint, json=body, params=params)
        record["http_status"] = response.status_code
        record.update({h: response.headers[h] for h in ("request-id", "character-cost") if h in response.headers})
        if response.status_code == 200:
            write_json(_answer(directory, name), response.json())
            record.update(state="received", completed_at=now(), response_sha256=digest(_answer(directory, name)))
            write_json(path, record)
            return
    except (httpx.HTTPError, OSError, ValueError) as error:
        record["failure_type"] = type(error).__name__
    refused = 400 <= record.get("http_status", 0) < 500 and record["http_status"] != 408
    record["state"] = "rejected" if refused else "unknown"
    if refused:
        record["error_code"] = error_code(response)
    write_json(path, record)
    if refused:
        raise ValueError(f"ElevenLabs refused the voice request with HTTP {record['http_status']} "
                         f"({record['error_code']}); nothing was made")
    raise UnknownSubmission(UNKNOWN[name])


def _response(directory, name):
    if digest(_answer(directory, name)) != _receipt(directory, name)["response_sha256"]:
        raise ValueError("Saved voice response changed; reconcile it without another POST")
    return read_json(_answer(directory, name))


def _previews(directory):
    """Write the preview files from the saved answer, or check the ones already there."""
    result = []
    for number, item in enumerate(_response(directory, PREVIEWS).get("previews") or [], 1):
        try:
            data = base64.b64decode(item["audio_base_64"], validate=True)
            voice = item["generated_voice_id"]
        except (KeyError, TypeError, binascii.Error):
            data = voice = None
        if not data or not voice:
            raise ValueError("Saved previews are incomplete; reconcile them without another POST")
        path = directory / f"preview-{number}.mp3"
        if not path.exists():
            temporary = path.with_suffix(".tmp")
            temporary.write_bytes(data)
            os.replace(temporary, path)
        elif path.read_bytes() != data:
            raise ValueError("A saved preview changed; refusing to overwrite it")
        result.append({"preview": number, "path": str(path), "duration_seconds": item.get("duration_secs"),
                       "generated_voice_id": voice})
    if not result:
        raise ValueError("ElevenLabs returned no previews; inspect the saved response")
    return result


def show_voice(root: Path, directory: Path):
    spec = _spec(read_json(directory / "request.json")["request"])
    check_request(directory, spec)
    summary = {"name": spec["name"], "provider": "elevenlabs", "state": _state(directory),
               "display_name": spec["display_name"], "previews": []}
    ids = {}
    if (_receipt(directory, PREVIEWS) or {}).get("state") == "received":
        for item in _previews(directory):
            ids[item["preview"]] = item.pop("generated_voice_id")
            summary["previews"].append(item)
    unresolved = {"previews_unknown": PREVIEWS, "keep_unknown": KEEP}.get(summary["state"])
    if unresolved:
        record = _receipt(directory, unresolved)
        summary["unresolved"] = {"advice": UNKNOWN[unresolved], **{key: record.get(key) for key in (
            "started_at", "http_status", "request-id", "failure_type")}}
    if summary["state"] != "archived":
        return summary
    path = directory / "manifest.json"
    manifest = read_json(path)
    if (manifest["request_sha256"] != spec_hash(spec) or manifest["voice_id"] != _response(directory, KEEP)["voice_id"]
            or ids.get(manifest["kept_preview"]) != _receipt(directory, KEEP)["request"]["generated_voice_id"]):
        raise ValueError("Voice profile differs from its saved request or provider response")
    return {**summary, "voice_id": manifest["voice_id"], "design_model": manifest["model"],
            "kept_preview": manifest["kept_preview"], "manifest": str(path), "sha256": digest(path),
            "listening": manifest["listening"]}


def _locked(root, name):
    lock = root / ".runtime/locks" / ("voice-" + name + ".lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    return FileLock(str(lock), timeout=0)


def create_voice(root: Path, raw_spec: dict):
    """Make the previews once. Nothing is stored in the account until keep_voice."""
    spec = _spec(raw_spec)
    directory = voice_directory(root, spec["name"])
    with _locked(root, spec["name"]):
        _settle(directory)
        planned = plan_voice(root, spec)
        if not planned["ready"]:
            raise ValueError("; ".join(planned["blockers"]))
        if planned["state"] == "new":
            settings = load_settings(root)
            client = ElevenLabs(root, settings)
            try:
                left = client.account()["credits_remaining"]
                if left is None or left < planned["estimated_credits"]:
                    raise ValueError("Remaining ElevenLabs credits do not cover the preview text")
                directory.mkdir(parents=True, exist_ok=True)
                write_json(directory / "request.json", {"request": spec, "sha256": spec_hash(spec)})
                body = {"voice_description": spec["prompt"], "text": spec["preview_text"], "model_id": spec["model"]}
                endpoint = "/v1/text-to-voice/design"
                if spec["base_voice"]:
                    endpoint = f"/v1/text-to-voice/{spec['base_voice']}/remix"
                    if spec["prompt_strength"] is not None:
                        body["prompt_strength"] = spec["prompt_strength"]
                _post(client, directory, PREVIEWS, endpoint, body, {"output_format": settings.elevenlabs_output_format})
            finally:
                client.close()
        return show_voice(root, directory)


def _find_kept(client, directory):
    """Settle an earlier attempt to store the voice by reading the account; a stored voice keeps its preview's ID."""
    record = _receipt(directory, KEEP)
    voice = record["request"]["generated_voice_id"]
    try:
        response = client.client.get(f"/v1/voices/{voice}")
        answer = response.json()
        detail = answer.get("detail") if response.status_code in (400, 404) else None
    except (httpx.HTTPError, ValueError, AttributeError) as error:
        raise UnknownSubmission(f"The account could not be read ({type(error).__name__}). " + UNKNOWN[KEEP]) from None
    if response.status_code == 200 and answer.get("voice_id") == voice:
        write_json(_answer(directory, KEEP), {"voice_id": voice, "found_in_account": now()})
        record.update(state="received", response_sha256=digest(_answer(directory, KEEP)))
    elif isinstance(detail, dict) and "voice_not_found" in (detail.get("code"), detail.get("status")):
        record.update(state="rejected", not_in_account=now())
    else:
        raise UnknownSubmission(f"The account could not be read (HTTP {response.status_code}). " + UNKNOWN[KEEP])
    write_json(directory / KEEP, record)
    return record["state"] == "received"


def keep_voice(root: Path, name: str, preview: int):
    """Store the chosen preview as a permanent voice. It takes one of the account's voice slots."""
    if not re.fullmatch(NAME, name):
        raise ValueError("Use the name of the voice request, for example smith-v1")
    directory = voice_directory(root, name)
    with _locked(root, name):
        if not (directory / "request.json").is_file():
            raise ValueError("No voice request with this name; run voice-create first")
        spec = _spec(read_json(directory / "request.json")["request"])
        check_request(directory, spec)
        _settle(directory)
        state = _state(directory)
        if state in ("new", "previews_unknown"):
            raise ValueError("There are no confirmed previews to choose from; see voice-show")
        choices = {p["preview"]: p["generated_voice_id"] for p in _previews(directory)}
        if preview not in choices:
            raise ValueError(f"Choose one of the previews {sorted(choices)}")
        earlier = _receipt(directory, KEEP)
        if earlier and earlier["state"] != "rejected" and earlier["request"]["generated_voice_id"] != choices[preview]:
            raise ValueError("Another preview was already chosen under this name; make a new voice for this one")
        if state in ("choose_preview", "keep_unknown"):
            settings = load_settings(root)
            if settings.mode == "only_local":
                raise ValueError("Only-local mode blocks storing a voice")
            client = ElevenLabs(root, settings)
            try:
                if not (state == "keep_unknown" and _find_kept(client, directory)):
                    account = client.account()
                    used, limit = account["voice_slots_used"], account["voice_limit"]
                    if used is not None and limit is not None and used >= limit:
                        raise ValueError(f"All {limit} voice slots are used; the user must free one on ElevenLabs")
                    _post(client, directory, KEEP, "/v1/text-to-voice",
                          {"voice_name": spec["display_name"], "voice_description": spec["prompt"],
                           "generated_voice_id": choices[preview]})
            finally:
                client.close()
        if not (directory / "manifest.json").exists():
            voice_id = _response(directory, KEEP).get("voice_id")
            if not isinstance(voice_id, str) or not voice_id.isalnum():
                raise ValueError("Saved response has no voice ID; reconcile it without another POST")
            write_json(directory / "manifest.json", {
                "schema_version": 1, "name": name, "provider": "elevenlabs", "voice_id": voice_id,
                "type": "remixed" if spec["base_voice"] else "designed", "model": spec["model"],
                "display_name": spec["display_name"], "request": spec, "request_sha256": spec_hash(spec),
                "kept_preview": preview, "archived_at": now(), "listening": "unreviewed"})
        return show_voice(root, directory)
