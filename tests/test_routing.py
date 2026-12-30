import pytest
from pydantic import ValidationError

from game_audio.cli import execute, parser
from game_audio.config import HUB_SOUNDGEN, capabilities, credential, plan
from game_audio.jobs import submit
from game_audio.models import GenerateRequest, Settings


def request(**changes):
    return GenerateRequest.model_validate({"name": "door", "kind": "sfx", "prompt": "A wooden door closing",
                                           "duration_seconds": 2, **changes})


@pytest.mark.parametrize("has_key", [False, True])
@pytest.mark.parametrize("kind", ["sfx", "ambience", "music"])
def test_unnamed_provider_goes_to_hub_soundgen_whatever_keys_exist(tmp_path, monkeypatch, has_key, kind):
    if has_key:
        monkeypatch.setenv("ELEVENLABS_API_KEY", "test-only-key")
    result = plan(tmp_path, request(kind=kind, duration_seconds=60), Settings())
    assert (result["provider"], result["model"], result["transport"]) == (HUB_SOUNDGEN, None, "skill")
    assert not result["ready"] and result["remote_calls"] == 0 and result["estimated_credits"] is None
    assert "hub-soundgen" in result["blockers"][0] and "import" in result["blockers"][0]
    with pytest.raises(ValueError, match="hub-soundgen"):
        submit(tmp_path, "generate", request(kind=kind, duration_seconds=60))
    assert not (tmp_path / ".assets").exists()
    with pytest.raises(ValueError, match="Set provider together with a model"):
        plan(tmp_path, request(kind=kind, duration_seconds=60, model="music_v2_5"), Settings())


def test_named_provider_needs_its_key(tmp_path, monkeypatch):
    unset = plan(tmp_path, request(provider="elevenlabs"), Settings())
    assert not unset["ready"] and "ELEVENLABS_API_KEY" in unset["blockers"][0]
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-only-not-a-real-key")
    assert plan(tmp_path, request(provider="elevenlabs"), Settings())["ready"]


@pytest.mark.parametrize("changes", [{}, {"provider": "elevenlabs"}, {"kind": "music"},
                                     {"kind": "music", "instrumental": False},
                                     {"kind": "dialogue", "duration_seconds": None}])
def test_only_local_blocks_every_generation_and_names_what_still_works(tmp_path, changes):
    with pytest.raises(ValueError, match="blocks all remote.*import and editing"):
        plan(tmp_path, request(**changes), Settings(mode="only_local"))


def test_song_with_vocals_goes_to_elevenlabs_music_without_being_named(tmp_path, monkeypatch):
    song = request(kind="music", duration_seconds=40, instrumental=False,
                   prompt="Tavern folk song, warm male voice, Korean.\n[Chorus]\n잔을 들어라, 밤은 길다")
    blocked = plan(tmp_path, song, Settings())
    assert (blocked["provider"], blocked["model"]) == ("elevenlabs", "music_v2_5")
    assert not blocked["ready"] and "ELEVENLABS_API_KEY" in blocked["blockers"][0]
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-only-key")
    ready = plan(tmp_path, song, Settings())
    assert ready["ready"] and ready["transport"] == "api" and "sing" in ready["reason"]
    assert plan(tmp_path, song.model_copy(update={"instrumental": True}), Settings())["provider"] == HUB_SOUNDGEN


def test_removed_local_models_are_rejected_but_saved_files_still_load():
    for provider in ("stable_audio", "ace_step", "qwen"):
        with pytest.raises(ValidationError):
            request(provider=provider)
    old = request().model_dump() | {"speaker": "Sohee", "steps": None}
    assert GenerateRequest.model_validate(old) == request()
    with pytest.raises(ValidationError):
        request(steps=8)
    settings = Settings.model_validate({"mode": "auto", "gpu_lock": "x.lock", "huggingface_token_file": "token",
                                        "local_backends": {"stable_audio": {"python": "python"}}, "music_defaults": {}})
    assert settings == Settings()


def test_doctor_reports_defaults_without_claiming_hub_access(tmp_path):
    report = capabilities(tmp_path, Settings())
    assert report["defaults"] == {"sfx": HUB_SOUNDGEN, "ambience": HUB_SOUNDGEN, "music": HUB_SOUNDGEN,
                                  "song_with_vocals": "elevenlabs", "dialogue": "elevenlabs"}
    assert report["mode"] == "auto" and "outside this runtime" in report["defaults_note"]
    assert "local" not in report


@pytest.mark.parametrize("model,note", [(None, None), ("eleven_text_to_sound_v2", "2027-03-01")])
def test_elevenlabs_sfx_uses_v3_and_flags_the_retiring_model(tmp_path, monkeypatch, model, note):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-only-key")
    result = plan(tmp_path, request(provider="elevenlabs", model=model), Settings())
    assert result["ready"] and result["model"] == (model or "eleven_text_to_sound_v3")
    assert (note in result["request_notes"][0]) if note else result["request_notes"] == []
    with pytest.raises(ValueError, match="eleven_text_to_sound_v3"):
        plan(tmp_path, request(provider="elevenlabs", model="eleven_text_to_sound_v1"), Settings())


def test_private_file_and_budget(tmp_path):
    private = tmp_path / ".secrets/elevenlabs_api_key"
    private.parent.mkdir()
    private.write_text("test-only-key\n", encoding="utf-8")
    assert credential(tmp_path, Settings())[1] == "key_file"
    result = plan(tmp_path, request(provider="elevenlabs", variants=3, max_credits=200), Settings())
    assert not result["ready"] and result["estimated_credits"] == 240
    private.write_text("two lines\nnot a key", encoding="utf-8")
    with pytest.raises(ValueError, match="one key"):
        credential(tmp_path, Settings())


def test_music_generation_does_not_claim_unverified_release_rights(tmp_path, monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-only-key")
    result = plan(tmp_path, request(kind="music", provider="elevenlabs", duration_seconds=30), Settings())
    assert result["ready"] and result["model"] == "music_v2_5"
    assert result["music_eligibility"]["status"] == "unverified"
    assert result["music_eligibility"]["evidence"] == ""


def test_request_music_evidence_is_scoped_and_cannot_override_local_mode(tmp_path, monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-only-key")
    settings = Settings()
    music = request(kind="music", provider="elevenlabs", duration_seconds=60,
                    music_eligibility_evidence="Mock private listening comparison only; not release permission")
    assert plan(tmp_path, music, settings)["model"] == "music_v2_5"
    assert not settings.elevenlabs_music_eligible and not settings.elevenlabs_music_evidence
    assert plan(tmp_path, music, settings)["music_eligibility"]["status"] == "recorded"
    assert plan(tmp_path, music.model_copy(update={"music_eligibility_evidence": ""}),
                settings)["music_eligibility"]["status"] == "unverified"
    with pytest.raises(ValueError, match="blocks all remote"):
        plan(tmp_path, music, Settings(mode="only_local"))
    with pytest.raises(ValueError, match="ElevenLabs music"):
        request(music_eligibility_evidence="Not applicable to effects")


def test_overlong_sfx_is_rejected_before_submission(tmp_path, monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-only-key")
    with pytest.raises(ValueError, match="450 characters"):
        plan(tmp_path, request(provider="elevenlabs", prompt="a" * 451), Settings())
    assert plan(tmp_path, request(provider="elevenlabs", prompt="a" * 450), Settings())["ready"]


def test_music_api_constraints_are_checked_before_submission(tmp_path, monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-only-key")
    settings = Settings(elevenlabs_music_eligible=True, elevenlabs_music_evidence="mock test only")
    music = request(kind="music", provider="elevenlabs", duration_seconds=32, prompt="a" * 4100)
    selected = plan(tmp_path, music, settings)
    assert selected["ready"] and selected["model"] == "music_v2_5"
    with pytest.raises(ValueError, match="4100 characters"):
        plan(tmp_path, music.model_copy(update={"prompt": "a" * 4101}), settings)
    for alias in ("eleven_music_v2", "eleven_music_v2_5"):
        with pytest.raises(ValueError, match="API model ID"):
            plan(tmp_path, music.model_copy(update={"model": alias}), settings)
    capped = plan(tmp_path, music.model_copy(update={"max_credits": 100}), settings)
    assert not capped["ready"] and "budget" in capped["blockers"][0]
    with pytest.raises(ValueError, match="blocks all remote"):
        plan(tmp_path, music, settings.model_copy(update={"mode": "only_local"}))


def test_declined_elevenlabs_key_keeps_the_other_routes(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    result = execute(parser().parse_args(["--root", str(tmp_path), "key-status", "declined"]))
    assert result["mode"] == "auto" and result["elevenlabs"]["key_prompt"] == "declined"
    assert result["gemini"]["generation_allowed"]


def test_doctor_tells_whether_local_speech_can_be_called(tmp_path, monkeypatch):
    for found in (None, "/bin/comfy-bridge"):
        monkeypatch.setattr("game_audio.config.shutil.which", lambda name, found=found: found)
        speech = capabilities(tmp_path, Settings())["local_speech"]
        assert speech == {"tool": "comfy-bridge", "command": found, "server_checked": False}
