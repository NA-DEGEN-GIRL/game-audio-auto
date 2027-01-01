from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Name = Annotated[str, Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}$")]
Provider = Literal["auto", "elevenlabs", "gemini"]
# Fields of the removed local models. Saved requests and settings may still contain them.
RETIRED_REQUEST_DEFAULTS = {"speaker": "Sohee", "steps": None}
RETIRED_SETTINGS = ("local_backends", "music_defaults", "gpu_lock", "huggingface_token_file")


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_strip_whitespace=True)


class Export(StrictModel):
    sample_rate: Literal[16000, 22050, 24000, 32000, 44100, 48000, 96000] = 48000
    channels: Literal["preserve", "mono", "stereo"] = "preserve"
    subtype: Literal["PCM_16", "PCM_24", "FLOAT"] = "PCM_24"


class Playback(StrictModel):
    intent: Literal["once", "loop", "sequence", "unspecified"] = "once"
    spatial: Literal["2d", "3d", "unspecified"] = "unspecified"
    avoid_immediate_repeat: bool = True
    pitch_range: tuple[float, float] = (1.0, 1.0)
    gain_range_db: tuple[float, float] = (0.0, 0.0)
    max_voices: int | None = Field(None, ge=1)
    cooldown_ms: int | None = Field(None, ge=0)
    # For an important sound: how far the music goes down while it plays.
    music_duck_db: float | None = Field(None, ge=-24, le=0)
    sync_anchor_seconds: float | None = Field(None, ge=0)
    notes: str = ""

    @model_validator(mode="after")
    def ranges(self):
        if self.pitch_range[0] <= 0 or self.pitch_range[0] > self.pitch_range[1]:
            raise ValueError("pitch_range must be positive and increasing")
        if self.gain_range_db[0] > self.gain_range_db[1]:
            raise ValueError("gain_range_db must be increasing")
        return self


class Origin(StrictModel):
    """Where a recording made by somebody else comes from. Edited versions keep it."""
    url: str = Field(min_length=1)
    page: str = ""
    license: str = Field(min_length=1)
    # The line the game has to show. Empty when the licence asks for none.
    credit: str = ""

    @model_validator(mode="after")
    def credit_for_attribution(self):
        if self.license.lower().replace("-", " ").startswith("cc by") and not self.credit:
            raise ValueError("A CC BY recording needs its credit line")
        return self


class GenerateRequest(StrictModel):
    name: Name
    kind: Literal["sfx", "ambience", "dialogue", "music"]
    prompt: str = Field(min_length=1, max_length=5000)
    provider: Provider = "auto"
    model: str | None = None
    duration_seconds: float | None = Field(None, gt=0, le=600)
    variants: int = Field(1, ge=1, le=100)
    seed: int = Field(42, ge=0, le=4294967295)
    purpose: str = ""
    acceptance: list[str] = Field(default_factory=list)
    playback: Playback = Field(default_factory=Playback)
    export: Export = Field(default_factory=Export)
    # Dialogue prompt contains the exact spoken text, including intentional audio tags.
    voice_id: str | None = None
    language: str = "ko"
    instruction: str = ""
    # Records the intended use; it does not change the provider.
    dialogue_role: Literal["unspecified", "character", "narration"] = "unspecified"
    reference_audio: str | None = None
    reference_text: str | None = None
    voice_mode: Literal["custom", "design", "clone"] = "custom"
    # ElevenLabs speech only. Lower is more emotional and less predictable; unset keeps the voice's own setting.
    stability: float | None = Field(None, ge=0, le=1)
    # ElevenLabs speech only. How closely a take keeps to the voice's sample; unset keeps the voice's own setting.
    similarity: float | None = Field(None, ge=0, le=1)
    # Auto keeps other providers untouched and finishes Gemini dialogue.
    dialogue_processing: Literal["auto", "none", "density"] = "auto"
    # ElevenLabs takes tempo and key in the prompt; planning rejects these two fields with that advice.
    bpm: int | None = Field(None, ge=30, le=300)
    key: str = ""
    # False asks for sung vocals, which only ElevenLabs Music makes. Put the lyrics in the prompt.
    instrumental: bool = True
    # Evidence for this request's actual use; does not grant account-wide music eligibility.
    music_eligibility_evidence: str = ""
    prompt_influence: float = Field(0.3, ge=0, le=1)
    # Retries repeat failed transient HTTP requests, not successful creative takes.
    max_retries: int = Field(2, ge=0, le=5)
    # Optional smaller user budget; planning includes the allowed retries.
    max_credits: int | None = Field(None, ge=1)

    @model_validator(mode="before")
    @classmethod
    def drop_retired_defaults(cls, data):
        # Lets saved jobs resume; a retired field with any other value is still rejected as unknown.
        if isinstance(data, dict):
            return {k: v for k, v in data.items()
                    if not (k in RETIRED_REQUEST_DEFAULTS and v == RETIRED_REQUEST_DEFAULTS[k])}
        return data

    @model_validator(mode="after")
    def applicable_fields(self):
        if self.music_eligibility_evidence and (self.kind != "music" or self.provider not in ("auto", "elevenlabs")):
            raise ValueError("Music eligibility evidence applies to ElevenLabs music or auto music routing")
        if self.kind != "dialogue" and (self.voice_id or self.reference_audio or self.instruction):
            raise ValueError("Voice fields apply only to dialogue")
        if (self.stability, self.similarity) != (None, None) and (self.kind != "dialogue" or self.provider == "gemini"):
            raise ValueError("Stability and similarity apply only to ElevenLabs dialogue")
        if self.kind != "dialogue" and self.dialogue_role != "unspecified":
            raise ValueError("Dialogue role applies only to dialogue")
        if self.kind != "dialogue" and self.dialogue_processing not in ("auto", "none"):
            raise ValueError("Dialogue processing applies only to dialogue")
        if self.kind != "music" and (self.bpm is not None or self.key):
            raise ValueError("BPM/key apply only to music")
        if self.kind == "dialogue" and self.voice_mode == "clone" and not self.reference_audio:
            raise ValueError("Cloning requires a supplied reference_audio")
        if self.kind != "dialogue" and self.duration_seconds is None:
            raise ValueError("Set duration_seconds for effects, ambience and music")
        return self


class EditRequest(StrictModel):
    name: Name
    source: str
    source_sha256: str | None = Field(None, pattern=r"^[a-f0-9]{64}$")
    parent_revision: str | None = None
    start_seconds: float = Field(0, ge=0)
    end_seconds: float | None = Field(None, gt=0)
    gain_db: float = Field(0, ge=-96, le=48)
    fade_in_seconds: float = Field(0, ge=0)
    fade_out_seconds: float = Field(0, ge=0)
    loop_crossfade_seconds: float = Field(0, ge=0)
    export: Export = Field(default_factory=Export)
    playback: Playback | None = None
    notes: str = ""

    @model_validator(mode="after")
    def trim(self):
        if self.end_seconds is not None and self.end_seconds <= self.start_seconds:
            raise ValueError("end_seconds must follow start_seconds")
        return self


class ImportRequest(StrictModel):
    name: Name
    source: str
    source_sha256: str | None = Field(None, pattern=r"^[a-f0-9]{64}$")
    kind: Literal["sfx", "ambience", "dialogue", "music"]
    provider: str = "supplied"
    model: str = "unknown"
    # hub: made by the hub-soundgen skill through Account Hub; request_id then holds its nonce.
    transport: Literal["supplied", "plugin", "sdk", "local", "hub"] = "supplied"
    request_id: str | None = None
    prompt: str = ""
    # For a recording somebody else made, such as one from a free library.
    origin: Origin | None = None
    notes: str = ""
    purpose: str = ""
    export: Export = Field(default_factory=Export)
    playback: Playback = Field(default_factory=Playback)


class FinishDialogueRequest(StrictModel):
    name: Name
    source: str
    source_sha256: str | None = Field(None, pattern=r"^[a-f0-9]{64}$")
    parent_revision: str | None = None
    preset: Literal["density"] = "density"
    low_shelf_db: float = Field(-2, ge=-6, le=0)
    presence_db: float = Field(1.5, ge=0, le=4.5)
    export: Export = Field(default_factory=Export)
    playback: Playback | None = None
    notes: str = ""


class Settings(StrictModel):
    mode: Literal["auto", "only_local"] = "auto"
    key_prompt: Literal["not_asked", "requested", "declined", "configured"] = "not_asked"
    elevenlabs_key_file: str = ".secrets/elevenlabs_api_key"
    gemini_key_file: str = ".secrets/gemini_api_key"
    elevenlabs_output_format: str = "mp3_44100_128"
    # This is an eligibility record, not a license grant.
    elevenlabs_music_eligible: bool = False
    elevenlabs_music_evidence: str = ""
    ffmpeg: str | None = None

    @model_validator(mode="before")
    @classmethod
    def drop_retired_settings(cls, data):
        return {k: v for k, v in data.items() if k not in RETIRED_SETTINGS} if isinstance(data, dict) else data


class Review(StrictModel):
    audio_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    listening: Literal["unreviewed", "pass", "needs_repair"] = "unreviewed"
    repetition: Literal["unreviewed", "pass", "needs_repair", "not_applicable"] = "unreviewed"
    integration: Literal["untested", "pass", "needs_repair", "not_applicable"] = "untested"
    method: str = ""
    listened_ranges_seconds: list[tuple[float, float]] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    findings: list[str] = Field(default_factory=list)
    untested: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def evidence_required(self):
        for start, end in self.listened_ranges_seconds:
            if start < 0 or end <= start:
                raise ValueError("Listening ranges must have 0 <= start < end")
        if self.listening != "unreviewed" and not (self.method and self.listened_ranges_seconds):
            raise ValueError("Listening decisions require actual method and listened ranges")
        if self.repetition in ("pass", "needs_repair") and not self.evidence:
            raise ValueError("Repetition review requires playback evidence")
        if self.integration in ("pass", "needs_repair") and not self.evidence:
            raise ValueError("Integration review requires project/playback evidence")
        return self
