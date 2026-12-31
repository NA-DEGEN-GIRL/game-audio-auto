import math
import os
import re
import shutil
from pathlib import Path

from .models import GenerateRequest, Settings
from .storage import read_json, resolve, write_json

# Effects, ambience and music are made by the hub-soundgen skill, outside this runtime.
HUB_SOUNDGEN = "hub_soundgen"
SFX_MODELS = ("eleven_text_to_sound_v3", "eleven_text_to_sound_v2")
# Removal dates published by ElevenLabs, checked 2026-12-28.
RETIRING_MODELS = {"eleven_text_to_sound_v2": "2027-03-01", "music_v1": "2027-01-31"}
# These read [tags] in square brackets and have no SSML.
TAGGED_SPEECH = ("eleven_v4", "eleven_v4_turbo", "eleven_v3")
# character_cost_multiplier in the ElevenLabs model list, read 2026-12-29.
HALF_PRICE_SPEECH = ("eleven_v4_turbo", "eleven_flash_v2_5")


def load_settings(root: Path):
    path = root / "audio-system.local.json"
    return Settings.model_validate(read_json(path)) if path.exists() else Settings()


def save_settings(root: Path, settings: Settings):
    write_json(root / "audio-system.local.json", settings.model_dump())


def credential(root: Path, settings: Settings):
    # Deliberately do not search unrelated files, shell history or credential stores.
    for name in ("ELEVENLABS_API_KEY", "ELEVEN_API_KEY"):
        value = os.environ.get(name, "").strip()
        if value:
            if any(c.isspace() for c in value):
                raise ValueError(f"{name} contains whitespace; fix its value privately")
            return value, "environment:" + name
    path = resolve(root, os.environ.get("ELEVENLABS_API_KEY_FILE") or settings.elevenlabs_key_file)
    if path.is_file():
        value = path.read_text(encoding="utf-8-sig").strip()
        if value:
            if any(c.isspace() for c in value):
                raise ValueError("The ElevenLabs key file must contain one key only")
            return value, "key_file"
    return None, None


def gemini_credential(root: Path, settings: Settings):
    # Gemini uses its own credential, independent of ElevenLabs.
    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        value = os.environ.get(name, "").strip()
        if value:
            if any(c.isspace() for c in value):
                raise ValueError(f"{name} contains whitespace; fix its value privately")
            return value, "environment:" + name
    path = resolve(root, os.environ.get("GEMINI_API_KEY_FILE") or settings.gemini_key_file)
    if path.is_file():
        value = path.read_text(encoding="utf-8-sig").strip()
        if value:
            if any(c.isspace() for c in value):
                raise ValueError("The Gemini key file must contain one key only")
            return value, "key_file"
    return None, None


def capabilities(root: Path, settings: Settings):
    key, source = credential(root, settings)
    gemini_key, gemini_source = gemini_credential(root, settings)
    return {
        "root": str(root), "mode": settings.mode,
        "defaults": {"sfx": HUB_SOUNDGEN, "ambience": HUB_SOUNDGEN, "music": HUB_SOUNDGEN,
                     "song_with_vocals": "elevenlabs", "dialogue": "elevenlabs"},
        "defaults_note": "Used when no provider is named. hub_soundgen is the hub-soundgen skill: it generates "
                         "outside this runtime and import brings its WAV in. There is no local generator here; "
                         "only_local blocks all generation and leaves import and editing",
        # Speech only, by name or for minor parts: see the skill's local-voices.md. Finding the command proves no server.
        "local_speech": {"tool": "comfy-bridge", "command": shutil.which("comfy-bridge"), "server_checked": False},
        "elevenlabs": {"key_present": bool(key), "key_source": source,
                       "key_prompt": settings.key_prompt, "account_checked": False,
                       "music_eligible": settings.elevenlabs_music_eligible},
        "gemini": {"key_present": bool(gemini_key), "key_source": gemini_source,
                   "account_checked": False,
                   "generation_allowed": settings.mode != "only_local" and bool(gemini_key)},
        "ffmpeg": settings.ffmpeg or shutil.which("ffmpeg"),
        "listening": "Requires an actual audio-capable reviewer; analysis is not listening",
    }


def list_credits(model, text, seconds=None):
    """ElevenLabs' documented credits for one take; None for music, which has no estimate here."""
    if model in SFX_MODELS:
        return seconds * 40
    if model.startswith("music"):
        return None
    return len(text) * (0.5 if model in HALF_PRICE_SPEECH else 1)


def billed_share(root: Path, model: str, wanted=20, look_back=300):
    """Credits really billed per listed credit: the highest of this model's latest receipts, or 1 without any.

    Accounts are billed differently. Here speech cost 0.27 of the list, so the list alone refused fitting limits.
    """
    folder = root / ".assets/jobs"
    if not folder.is_dir():
        return 1.0
    with os.scandir(folder) as entries:
        latest = sorted((e for e in entries if e.name.endswith(".json")), key=lambda e: -e.stat().st_mtime)
    shares = []
    for entry in latest[:look_back]:
        job = read_json(Path(entry.path))
        selection = job.get("selection") or {}
        if (selection.get("provider"), selection.get("model")) != ("elevenlabs", model):
            continue
        for path in Path(job["revision"]).glob("take-*/remote.json"):
            receipt = read_json(path)
            sent = receipt.get("request", {})
            listed = list_credits(model, sent.get("text", ""), sent.get("duration_seconds"))
            if receipt.get("character-cost") and listed:
                shares.append(float(receipt["character-cost"]) / listed)
        if len(shares) >= wanted:
            break
    return max(shares, default=1.0)


def voice_owner(voice_id):
    """ElevenLabs IDs are 20 letters and digits, stored Gemini voices start with voice_. Other IDs do not tell."""
    if not voice_id:
        return None
    if voice_id.startswith("voice_"):
        return "gemini"
    return "elevenlabs" if re.fullmatch(r"[A-Za-z0-9]{20}", voice_id) else None


def select_provider(root: Path, request: GenerateRequest, settings: Settings):
    provider = request.provider
    reason = "User/request selected provider"
    if settings.mode == "only_local":
        raise ValueError("Only-local mode blocks all remote generation; import and editing still work. A spoken line can "
                         "be made with comfy-bridge and imported (see the skill's local-voices.md); for anything else "
                         "select auto mode first")
    if provider == "auto":
        if request.kind == "dialogue":
            # A line for an existing Gemini character stays with Gemini; an unclear voice is never guessed.
            owner = voice_owner(request.voice_id)
            if request.voice_id and not owner:
                raise ValueError("This voice_id does not show whose voice it is. Set provider with it; for a character "
                                 "made here use the voice_id from voice-show, not the character's name")
            if (request.model or "").startswith("gemini-") or (owner == "gemini" and not request.model):
                provider, reason = "gemini", "This voice or model belongs to Gemini"
            else:
                provider, reason = "elevenlabs", "Speech default"
        elif request.kind == "music" and not request.instrumental:
            provider, reason = "elevenlabs", "Default for songs with vocals; hub-soundgen does not sing"
        elif request.model:
            raise ValueError("Set provider together with a model; without a provider the tool is chosen by "
                             "the kind of sound")
        else:
            provider, reason = HUB_SOUNDGEN, "Default for effects, ambience and instrumental music"
    if provider == HUB_SOUNDGEN:
        return provider, None, reason
    if provider == "gemini" and request.kind != "dialogue":
        raise ValueError(f"{provider} does not support {request.kind}")
    if voice_owner(request.voice_id) not in (None, provider):
        raise ValueError(f"This voice_id belongs to {voice_owner(request.voice_id)}, not to {provider}; "
                         "keep a character's provider, model and voice together")
    model = request.model
    if not model:
        if provider == "elevenlabs":
            model = {"sfx": SFX_MODELS[0], "ambience": SFX_MODELS[0],
                     "dialogue": "eleven_v4", "music": "music_v2_5"}[request.kind]
        else:
            model = "gemini-3.8-flash-tts"
    return provider, model, reason


def plan(root: Path, request: GenerateRequest, settings: Settings):
    provider, model, reason = select_provider(root, request, settings)
    blockers = []
    estimated_credits = share = None
    music_eligibility = None
    character_voice = None
    if provider == HUB_SOUNDGEN:
        blockers.append("Make this sound with the hub-soundgen skill, then bring its WAV in with import and "
                        'transport "hub". To generate here instead, name elevenlabs')
    elif provider == "elevenlabs":
        if not credential(root, settings)[0]:
            blockers.append("Set ELEVENLABS_API_KEY or the configured ElevenLabs key file")
        if request.kind in ("sfx", "ambience"):
            if len(request.prompt) > 450:
                raise ValueError("ElevenLabs SFX prompts must be at most 450 characters")
            if not 0.5 <= request.duration_seconds <= 30:
                raise ValueError("ElevenLabs SFX duration must be 0.5–30 seconds")
            if model not in SFX_MODELS:
                raise ValueError("Select eleven_text_to_sound_v3, or eleven_text_to_sound_v2 until its removal")
        elif request.kind == "dialogue":
            if not request.voice_id:
                blockers.append("Select a voice_id: library-voices finds native speakers, voice-create makes a new voice")
            else:
                from .character_voices import voice_for_synthesis
                character_voice = voice_for_synthesis(root, request.voice_id)
            if request.instruction:
                raise ValueError("instruction is a Gemini field. For ElevenLabs write the acting direction into prompt "
                                 "as a [tag] before the words it applies to")
            if model in TAGGED_SPEECH and re.search(r"<[^<>]+>", request.prompt):
                raise ValueError("ElevenLabs reads [tags] in square brackets; <tags> belong to Gemini and SSML "
                                 "is not supported by this model")
            if request.reference_audio or request.reference_text or request.voice_mode != "custom":
                raise ValueError("ElevenLabs dialogue uses an existing voice_id; "
                                 "voice creation is a separate authoring action")
            if not re.fullmatch(r"[a-z]{2,3}", request.language):
                raise ValueError("ElevenLabs takes a language code without a region, for example ko or en")
            if request.duration_seconds:
                raise ValueError("TTS cannot guarantee duration; omit duration_seconds and inspect the result")
            if model not in (*TAGGED_SPEECH, "eleven_multilingual_v2", "eleven_flash_v2_5"):
                raise ValueError("Select a supported ElevenLabs TTS model")
        else:
            evidence = request.music_eligibility_evidence or (
                settings.elevenlabs_music_evidence if settings.elevenlabs_music_eligible else "")
            music_eligibility = {"status": "recorded" if evidence else "unverified",
                                 "evidence": evidence,
                                 "note": "Use-specific evidence, not a license grant or release approval"}
            if len(request.prompt) > 4100:
                raise ValueError("Eleven Music prompts must be at most 4100 characters")
            if not 3 <= request.duration_seconds <= 600:
                raise ValueError("Eleven Music duration must be 3–600 seconds")
            if model not in ("music_v1", "music_v2", "music_v2_5"):
                raise ValueError("Use an API model ID: music_v2_5, music_v2 or music_v1; "
                                 "plugin model IDs are not REST model IDs")
            if request.bpm or request.key:
                raise ValueError("For Eleven Music, include BPM/key in the prompt; they are not exact API controls")
        listed = list_credits(model, request.prompt, request.duration_seconds)
        if listed is not None:
            share = billed_share(root, model)
            estimated_credits = request.variants * math.ceil(round(listed * share, 6))
        if request.max_credits is not None:
            if estimated_credits is None:
                blockers.append("This adapter cannot enforce a credit estimate for music; resolve the budget first")
            elif estimated_credits > request.max_credits:
                blockers.append(f"Estimated {estimated_credits} credits exceed max_credits; reduce variants")
    else:
        if model not in ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"):
            raise ValueError("Select gemini-3.8-flash-tts or gemini-3.8-flash-lite-tts")
        if request.reference_audio or request.reference_text or request.voice_mode != "custom":
            raise ValueError("Gemini dialogue uses an existing voice_id; voice creation is a separate action")
        if request.duration_seconds:
            raise ValueError("TTS cannot guarantee duration; omit duration_seconds and inspect the result")
        if (request.stability, request.similarity) != (None, None):
            raise ValueError("Stability and similarity apply only to ElevenLabs dialogue")
        if re.search(r"\[[^\[\]]+\]", request.prompt):
            raise ValueError("[tags] in square brackets belong to ElevenLabs. For Gemini write the direction into "
                             "instruction and single sounds as <tags>")
        if len(request.instruction) > 1000:
            raise ValueError("Keep Gemini turn-level acting instruction at most 1000 characters")
        if not request.voice_id:
            blockers.append("Select an observed Gemini voice_id using gemini-voices or a saved voice profile")
        else:
            from .character_voices import voice_for_synthesis
            character_voice = voice_for_synthesis(root, request.voice_id)
            if character_voice and not request.model:  # A Flash-Lite character stays on Flash-Lite.
                model = character_voice.get("model", model)
        if not gemini_credential(root, settings)[0]:
            blockers.append("Set GEMINI_API_KEY, GOOGLE_API_KEY, or the configured Gemini key file")
        if request.max_credits is not None:
            blockers.append("max_credits uses ElevenLabs units and cannot cap Gemini billing; "
                            "resolve that budget and omit max_credits before Gemini generation")
    remote = provider != HUB_SOUNDGEN
    return {
        "provider": provider, "model": model, "reason": reason,
        "dialogue_processing": ("density" if provider == "gemini" and request.kind == "dialogue"
                                 else "none") if request.dialogue_processing == "auto"
                                else request.dialogue_processing,
        "transport": "api" if remote else "skill",
        "mode": settings.mode,
        "variants": request.variants,
        "remote_calls": request.variants if remote else 0,
        "automatic_paid_retries": request.max_retries if remote else 0,
        "max_remote_calls": request.variants * (1 + request.max_retries) if remote else 0,
        "estimated_credits": estimated_credits,
        "estimated_max_credits": estimated_credits * (1 + request.max_retries)
                                 if estimated_credits is not None else None,
        "music_eligibility": music_eligibility,
        "character_voice": character_voice,
        "request_notes": ["Gemini seed and language fields are metadata only; language is inferred from text"]
                         if provider == "gemini" else
                         [f"{model} is removed by ElevenLabs on {RETIRING_MODELS[model]}"]
                         if model in RETIRING_MODELS else [],
        "billed_share": share,
        "estimate_note": "Local estimate: listed credits times billed_share, the highest share this account was "
                         "really billed in its latest takes of this model (1 without any). max_credits is checked "
                         "again before every attempt. A library voice with a rate above 1 costs that many times more",
        "ready": not blockers, "blockers": blockers,
    }
