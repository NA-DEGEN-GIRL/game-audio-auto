import json

import httpx
import pytest

from game_audio.config import plan
from game_audio.elevenlabs import ElevenLabs, UnknownSubmission
from game_audio.models import GenerateRequest, Settings
from game_audio.storage import read_json, write_json


def make_client(root, monkeypatch, handler):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-only-key")
    return ElevenLabs(root, Settings(), transport=httpx.MockTransport(handler))


def request():
    return GenerateRequest(name="sfx", kind="sfx", prompt="A wooden door closing", duration_seconds=1)


def test_receipt_is_saved_before_post_and_download_reused(tmp_path, monkeypatch):
    posts = []

    def handler(req):
        assert read_json(tmp_path / "remote.json")["state"] == "submitting"
        assert req.url.host == "api.elevenlabs.io"
        posts.append(req)
        return httpx.Response(200, content=b"mock-audio", headers={"request-id": "r1", "character-cost": "40"})

    client = make_client(tmp_path, monkeypatch, handler)
    try:
        first = client.generate(request(), {"model": "eleven_text_to_sound_v2"}, tmp_path, "mp3_44100_128")
        second = client.generate(request(), {"model": "eleven_text_to_sound_v2"}, tmp_path, "mp3_44100_128")
        assert first[0] == second[0] and len(posts) == 1
        assert "test-only-key" not in (tmp_path / "remote.json").read_text()
    finally:
        client.close()


def test_sfx_v3_and_loop_reach_the_official_api(tmp_path, monkeypatch):
    rain = GenerateRequest(name="rain", kind="ambience", provider="elevenlabs", prompt="Soft rain on a tent",
                           duration_seconds=8, playback={"intent": "loop"})

    def handler(req):
        assert req.url.path == "/v1/sound-generation" and req.url.params["output_format"] == "mp3_44100_192"
        assert json.loads(req.content) == {"text": rain.prompt, "model_id": "eleven_text_to_sound_v3",
                                           "duration_seconds": 8, "loop": True, "prompt_influence": 0.3}
        return httpx.Response(200, content=b"rain", headers={"character-cost": "320"})

    client = make_client(tmp_path, monkeypatch, handler)
    try:
        _, receipt = client.generate(rain, plan(tmp_path, rain, Settings()), tmp_path, "mp3_44100_192")
        assert receipt["model"] == "eleven_text_to_sound_v3" and receipt["character-cost"] == "320"
    finally:
        client.close()


@pytest.mark.parametrize("failure", ["timeout", "empty", "rejected"])
def test_uncertain_or_rejected_attempt_is_never_reposted(tmp_path, monkeypatch, failure):
    calls = []

    def handler(req):
        calls.append(req)
        if failure == "timeout":
            raise httpx.ReadTimeout("mock timeout", request=req)
        return httpx.Response({"server": 503, "empty": 200, "rejected": 422}[failure], content=b"")

    client = make_client(tmp_path, monkeypatch, handler)
    try:
        with pytest.raises((UnknownSubmission, ValueError)):
            client.generate(request(), {"model": "eleven_text_to_sound_v2"}, tmp_path, "mp3_44100_128")
        with pytest.raises(UnknownSubmission):
            client.generate(request(), {"model": "eleven_text_to_sound_v2"}, tmp_path, "mp3_44100_128")
        assert len(calls) == 1
    finally:
        client.close()


def test_history_recovery_requires_identity_not_only_repeated_text(tmp_path, monkeypatch):
    record = {"state": "unknown", "endpoint": "/v1/sound-generation", "request-id": "original",
              "model": "eleven_text_to_sound_v2", "request": {"text": request().prompt}}
    write_json(tmp_path / "remote.json", record)
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(200, json={"request_id": "other", "model_id": record["model"],
                                         "text": request().prompt})

    client = make_client(tmp_path, monkeypatch, handler)
    try:
        with pytest.raises(ValueError, match="request ID"):
            client.recover_history(tmp_path, "different-history")
        assert len(calls) == 1 and all(req.method == "GET" for req in calls)
    finally:
        client.close()


@pytest.mark.parametrize("model", [None, "music_v2_5", "music_v2", "music_v1"])
def test_music_model_reaches_official_api_and_saved_provenance(tmp_path, monkeypatch, model):
    calls = []
    expected_model = model or "music_v2_5"
    music = GenerateRequest(name="boss", kind="music", provider="elevenlabs", model=model,
                            prompt="Menacing instrumental boss battle in D minor at 156 BPM",
                            duration_seconds=32.125)

    def handler(req):
        calls.append(req)
        assert req.method == "POST" and req.url.path == "/v1/music"
        assert req.url.host == "api.elevenlabs.io"
        assert req.url.params["output_format"] == "auto"
        assert req.headers["xi-api-key"] == "test-only-key"
        assert json.loads(req.content) == {
            "prompt": music.prompt, "model_id": expected_model,
            "music_length_ms": 32125, "force_instrumental": True,
        }  # No seed: the prompt API rejects it.
        pending = read_json(tmp_path / "remote.json")
        assert pending["state"] == "submitting" and pending["model"] == expected_model
        return httpx.Response(200, content=b"mock-music", headers={
            "content-type": "audio/mpeg", "song-id": "song-v25", "request-id": "music-request",
        })

    client = make_client(tmp_path, monkeypatch, handler)
    try:
        selected = plan(tmp_path, music, Settings(
            elevenlabs_music_eligible=True, elevenlabs_music_evidence="mock test only"))
        assert selected["transport"] == "api" and selected["model"] == expected_model
        raw, receipt = client.generate(music, selected, tmp_path, "mp3_44100_128")
        assert raw.read_bytes() == b"mock-music"
        assert receipt["song-id"] == "song-v25" and receipt["request-id"] == "music-request"
        assert receipt["model"] == expected_model and receipt["seed_sent"] is False
        assert client.generate(music, selected, tmp_path, "mp3_44100_128")[0] == raw
        assert len(calls) == 1
    finally:
        client.close()


def test_song_sends_its_lyrics_and_allows_vocals(tmp_path, monkeypatch):
    lyrics = "[Verse]\n등불 아래 모여 앉아\n[Chorus]\n잔을 들어라, 밤은 길다"
    song = GenerateRequest(name="tavern", kind="music", instrumental=False, duration_seconds=40,
                           prompt="Warm tavern folk song, male lead, sung in Korean.\n" + lyrics)
    bodies = []

    def handler(req):
        bodies.append(json.loads(req.content))
        return httpx.Response(200, content=b"mock-song", headers={"song-id": "song-1"})

    client = make_client(tmp_path, monkeypatch, handler)
    try:
        client.generate(song, plan(tmp_path, song, Settings()), tmp_path, "mp3_44100_128")
        assert bodies == [{"prompt": song.prompt, "model_id": "music_v2_5", "music_length_ms": 40000,
                           "force_instrumental": False}]
    finally:
        client.close()


def test_music_v25_rejection_never_downgrades_or_reposts(tmp_path, monkeypatch):
    calls = []

    def handler(req):
        calls.append(json.loads(req.content)["model_id"])
        return httpx.Response(422, json={"detail": "model unavailable"})

    client = make_client(tmp_path, monkeypatch, handler)
    music = GenerateRequest(name="boss", kind="music", provider="elevenlabs", model="music_v2_5",
                            prompt="Dark instrumental boss battle", duration_seconds=32)
    try:
        with pytest.raises(ValueError, match="HTTP 422"):
            client.generate(music, {"model": "music_v2_5"}, tmp_path, "auto")
        with pytest.raises(UnknownSubmission):
            client.generate(music, {"model": "music_v2_5"}, tmp_path, "auto")
        assert calls == ["music_v2_5"]
        assert read_json(tmp_path / "remote.json")["state"] == "rejected"
    finally:
        client.close()


@pytest.mark.parametrize("model", [None, "eleven_v4", "eleven_v4_turbo", "eleven_v3"])
def test_dialogue_v4_default_and_explicit_models_reach_api(tmp_path, monkeypatch, model):
    calls = []
    expected = model or "eleven_v4"
    dialogue = GenerateRequest(name="boss-dialogue", kind="dialogue", provider="elevenlabs", model=model,
                               voice_id="observed-voice", prompt="[angry] 물러서라.", language="ko")

    def handler(req):
        calls.append(req)
        assert req.url.path == "/v1/text-to-speech/observed-voice"
        assert json.loads(req.content) == {"text": dialogue.prompt, "model_id": expected,
                                           "seed": 42, "language_code": "ko"}
        assert read_json(tmp_path / "remote.json")["model"] == expected
        return httpx.Response(200, content=b"speech", headers={"request-id": "speech-1"})

    client = make_client(tmp_path, monkeypatch, handler)
    try:
        selected = plan(tmp_path, dialogue, Settings())
        assert selected["provider"] == "elevenlabs" and selected["model"] == expected
        assert selected["dialogue_processing"] == "none"
        raw, receipt = client.generate(dialogue, selected, tmp_path, "mp3_44100_128")
        assert raw.read_bytes() == b"speech" and receipt["model"] == expected
        assert client.generate(dialogue, selected, tmp_path, "mp3_44100_128")[0] == raw
        assert len(calls) == 1
    finally:
        client.close()


def test_voice_settings_are_sent_only_when_set_and_only_for_elevenlabs_speech(tmp_path, monkeypatch):
    spec = {"name": "shout", "kind": "dialogue", "provider": "elevenlabs", "voice_id": "observed", "prompt": "물러나!"}
    sent = []

    def handler(req):
        sent.append(json.loads(req.content))
        return httpx.Response(200, content=b"speech")

    client = make_client(tmp_path, monkeypatch, handler)
    try:
        shout = GenerateRequest(**spec, stability=0)
        client.generate(shout, plan(tmp_path, shout, Settings()), tmp_path, "mp3_44100_128")
        for name, settings in (("close", {"similarity": 1}), ("plain", {})):
            line = GenerateRequest(**spec, **settings)
            (tmp_path / name).mkdir()
            client.generate(line, plan(tmp_path, line, Settings()), tmp_path / name, "mp3_44100_128")
    finally:
        client.close()
    assert [body.get("voice_settings") for body in sent] == [{"stability": 0}, {"similarity_boost": 1}, None]
    for wrong in ({"provider": "gemini"}, {"kind": "sfx", "voice_id": None, "duration_seconds": 1}):
        with pytest.raises(ValueError, match="Stability"):
            GenerateRequest(**{**spec, **wrong}, stability=0)
        with pytest.raises(ValueError, match="similarity"):
            GenerateRequest(**{**spec, **wrong}, similarity=1)


def test_library_search_reads_on_until_it_has_native_speakers(tmp_path, monkeypatch):
    pages = []

    def handler(req):
        assert req.method == "GET" and req.url.path == "/v1/shared-voices"
        params = dict(req.url.params)
        pages.append(params.pop("page"))
        assert params == {"page_size": "100", "locale": "ko-KR", "include_custom_rates": "false", "gender": "male"}
        rows = [{"voice_id": "en" + pages[-1], "locale": "en-US"}]  # Supports Korean, is not a native speaker.
        if pages[-1] == "1":
            rows.append({"voice_id": "v1", "name": "Hero", "locale": "ko-KR", "public_owner_id": "private-owner",
                         "notice_period": 730, "rate": 1.0})
        return httpx.Response(200, json={"has_more": pages[-1] != "2", "total_count": 10550, "voices": rows})

    monkeypatch.setattr("game_audio.elevenlabs.time.sleep", lambda seconds: None)

    client = make_client(tmp_path, monkeypatch, handler)
    try:
        found = client.library("ko-KR", gender="male", age=None)
    finally:
        client.close()
    assert pages == ["0", "1", "2"] and found["next_page"] is None
    assert [v["voice_id"] for v in found["voices"]] == ["v1"] and found["voices"][0]["notice_period"] == 730
    assert "public_owner_id" not in found["voices"][0]


def test_unnamed_speech_uses_v4_and_an_existing_gemini_voice_stays_with_gemini(tmp_path, monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-only-key")
    line = {"name": "line", "kind": "dialogue", "prompt": "[whispers] 조용히 따라와."}

    def planned(**changes):
        return plan(tmp_path, GenerateRequest(**{**line, **changes}), Settings())

    native = "5jojB5CKi8NRVDTBYUFc"
    result = planned(voice_id=native, stability=0.3, dialogue_role="narration")
    assert result["ready"] and (result["provider"], result["model"]) == ("elevenlabs", "eleven_v4")
    assert planned(voice_id=native, model="eleven_v3")["model"] == "eleven_v3"
    assert not planned()["ready"] and "voice-create" in planned()["blockers"][0]
    spoken = {"prompt": "조용히 따라와."}
    for gemini in ({"voice_id": "voice_71plqfu8c850"}, {"voice_id": "Kore", "provider": "gemini"},
                   {"model": "gemini-3.8-flash-tts"}):
        assert planned(**spoken, **gemini)["provider"] == "gemini"
    for unclear in ("Kore", "smith-v1", "REPLACE_WITH_VOICE_ID", native[:-1]):
        for model in (None, "eleven_v4"):
            with pytest.raises(ValueError, match="whose voice"):
                planned(voice_id=unclear, model=model)
    assert planned(voice_id=native, model="eleven_v4_turbo")["estimated_credits"] == 10
    for changes, message in (({"instruction": "angry"}, r"\[tag\]"), ({"prompt": "<shout> 물러나!"}, "square brackets"),
                             ({"provider": "elevenlabs", "voice_id": "voice_71plqfu8c850"}, "belongs to gemini"),
                             ({"provider": "gemini"}, "belongs to elevenlabs"), ({"language": "ko-KR"}, "region"),
                             ({"provider": "gemini", "voice_id": "voice_71plqfu8c850"}, "belong to ElevenLabs")):
        with pytest.raises(ValueError, match=message):
            planned(**{"voice_id": native, **changes})
    assert planned(voice_id=native, model="eleven_multilingual_v2", prompt='하나 <break time="1s"/> 둘')["ready"]
    monkeypatch.delenv("ELEVENLABS_API_KEY")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    missing = planned(voice_id=native)
    assert missing["provider"] == "elevenlabs" and not missing["ready"]


def test_v4_rejection_keeps_selected_model_and_does_not_retry(tmp_path, monkeypatch):
    calls = []

    def handler(req):
        calls.append(json.loads(req.content)["model_id"])
        return httpx.Response(422, json={"detail": "model unavailable"})

    client = make_client(tmp_path, monkeypatch, handler)
    dialogue = GenerateRequest(name="test", kind="dialogue", provider="elevenlabs", model="eleven_v4",
                               voice_id="observed", prompt="안녕")
    try:
        selected = plan(tmp_path, dialogue, Settings())
        with pytest.raises(ValueError, match="HTTP 422"):
            client.generate(dialogue, selected, tmp_path, "mp3_44100_128")
        with pytest.raises(UnknownSubmission):
            client.generate(dialogue, selected, tmp_path, "mp3_44100_128")
        assert calls == ["eleven_v4"]
    finally:
        client.close()


@pytest.mark.parametrize("answers, waits, message", [
    ([429, 503, 200], [2, 4], None),
    ([429] * 5, [2, 4, 8, 16], "HTTP 429"),
    ([401], [], "HTTP 401"),
])
def test_reading_the_account_waits_out_a_rate_limit(tmp_path, monkeypatch, answers, waits, message):
    slept, left = [], list(answers)
    monkeypatch.setattr("game_audio.elevenlabs.time.sleep", slept.append)
    client = make_client(tmp_path, monkeypatch, lambda req: httpx.Response(
        left.pop(0), json={"character_count": 10, "character_limit": 50}))
    try:
        if message:
            with pytest.raises(ValueError, match=message):
                client.account()
        else:
            assert client.account()["credits_remaining"] == 40
        assert slept == waits and not left
    finally:
        client.close()
