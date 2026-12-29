import base64
import json
from pathlib import Path

import httpx
import pytest

import game_audio.elevenlabs_voices as eleven_voices
from game_audio.character_voices import create_voice, plan_voice, show_voice
from game_audio.cli import execute, parser
from game_audio.config import plan
from game_audio.elevenlabs import ElevenLabs, UnknownSubmission
from game_audio.elevenlabs_voices import keep_voice
from game_audio.models import GenerateRequest, Settings
from game_audio.storage import read_json, write_json

SPEC = {"provider": "elevenlabs", "name": "smith-v1", "display_name": "늙은 대장장이",
        "prompt": "An old Korean blacksmith with a low, gravelly voice and a slow, dry delivery.",
        "preview_text": "어서 오게. 이 검은 쉽게 부러지지 않아. " * 5}
VOICE = "abcdefghij0123456789"


@pytest.fixture
def service(tmp_path, monkeypatch):
    """Account with free slots; answers per endpoint can be replaced by a test."""
    posts = []
    account = {"character_count": 0, "character_limit": 5000, "voice_slots_used": 0, "voice_limit": 30}
    answers = {"design": lambda: httpx.Response(200, json={"text": SPEC["preview_text"], "previews": [
        {"audio_base_64": base64.b64encode(f"mp3-{n}".encode()).decode(), "generated_voice_id": f"generated{n}",
         "media_type": "audio/mpeg", "duration_secs": 9.5} for n in (1, 2, 3)]}),
        "text-to-voice": lambda: httpx.Response(200, json={"voice_id": VOICE})}
    answers["remix"] = answers["design"]

    def handler(req):
        if req.url.path.startswith("/v1/voices/"):
            return answers["stored"]()
        if req.method == "GET":
            assert req.url.path == "/v1/user/subscription"
            return httpx.Response(200, json=account)
        posts.append((req.url.path, json.loads(req.content)))
        return answers[req.url.path.rsplit("/", 1)[-1]]()

    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-only-key")
    monkeypatch.setattr(eleven_voices, "ElevenLabs", lambda root, settings: ElevenLabs(
        root, settings, transport=httpx.MockTransport(handler)))
    return posts, answers, account


def test_previews_first_then_one_becomes_the_character(tmp_path, service):
    posts, _, _ = service
    planned = plan_voice(tmp_path, SPEC)
    assert planned["ready"] and planned["estimated_credits"] == len(SPEC["preview_text"].strip()) and not posts
    made = create_voice(tmp_path, SPEC)
    assert made["state"] == "choose_preview" and "voice_id" not in made
    assert [Path(p["path"]).read_bytes() for p in made["previews"]] == [b"mp3-1", b"mp3-2", b"mp3-3"]
    assert create_voice(tmp_path, SPEC) == made and len(posts) == 1
    assert posts[0] == ("/v1/text-to-voice/design", {"voice_description": SPEC["prompt"], "model_id": "eleven_ttv_v4",
                                                     "text": SPEC["preview_text"].strip()})
    with pytest.raises(ValueError, match=r"\[1, 2, 3\]"):
        keep_voice(tmp_path, "smith-v1", 4)
    kept = execute(parser().parse_args(["--root", str(tmp_path), "voice-keep", "smith-v1", "--preview", "2"]))
    assert kept["voice_id"] == VOICE and kept["kept_preview"] == 2 and kept["listening"] == "unreviewed"
    assert posts[1] == ("/v1/text-to-voice", {"voice_name": "늙은 대장장이", "voice_description": SPEC["prompt"],
                                              "generated_voice_id": "generated2"})
    assert keep_voice(tmp_path, "smith-v1", 2) == kept == show_voice(tmp_path, "smith-v1") and len(posts) == 2
    with pytest.raises(ValueError, match="already chosen"):
        keep_voice(tmp_path, "smith-v1", 1)
    line = plan(tmp_path, GenerateRequest(name="hi", kind="dialogue", prompt="어서 오게.", voice_id=VOICE), Settings())
    assert line["ready"] and line["character_voice"]["sha256"] == kept["sha256"]
    with pytest.raises(ValueError, match="different design"):
        create_voice(tmp_path, {**SPEC, "display_name": "다른 이름"})


def test_remix_describes_the_change_of_a_base_voice(tmp_path, service):
    remix = {**SPEC, "base_voice": VOICE, "prompt": "Much older, with a rougher edge.", "prompt_strength": 0.3}
    assert plan_voice(tmp_path, remix)["operation"] == "remix"
    create_voice(tmp_path, remix)
    path, body = service[0][0]
    assert path == f"/v1/text-to-voice/{VOICE}/remix"
    assert body["prompt_strength"] == 0.3 and body["model_id"] == "eleven_ttv_v4"
    for wrong in ({"prompt_strength": 0.3}, {"preview_text": "짧다"}, {"prompt": "old man"}, {"name": "con"}):
        with pytest.raises(ValueError):
            plan_voice(tmp_path, {**SPEC, **wrong})


def test_a_refusal_can_be_sent_again_but_an_unknown_outcome_cannot(tmp_path, service):
    posts, answers, _ = service
    good = answers["design"]
    answers["design"] = lambda: httpx.Response(422, json={"detail": {"status": "secret detail"}})
    with pytest.raises(ValueError, match="HTTP 422"):
        create_voice(tmp_path, SPEC)
    answers["design"] = good
    assert create_voice(tmp_path, SPEC)["state"] == "choose_preview"
    receipt = read_json(tmp_path / ".assets/voices/smith-v1/remote.json")
    assert receipt["earlier_attempts"][0]["http_status"] == 422 and "secret detail" not in json.dumps(receipt)

    def lost():
        raise httpx.ReadTimeout("lost")
    for outcome in (lost, lambda: httpx.Response(500)):
        name = f"lost-{len(posts)}"
        answers["design"] = outcome
        with pytest.raises(UnknownSubmission):
            create_voice(tmp_path, {**SPEC, "name": name})
        sent = len(posts)
        assert plan_voice(tmp_path, {**SPEC, "name": name})["state"] == "previews_unknown"
        assert "cannot be fetched again" in show_voice(tmp_path, name)["unresolved"]["advice"]
        with pytest.raises(ValueError, match="ask the user"):
            create_voice(tmp_path, {**SPEC, "name": name})
        with pytest.raises(ValueError, match="no confirmed previews"):
            keep_voice(tmp_path, name, 1)
        assert len(posts) == sent


@pytest.mark.parametrize("stored", [True, False])
def test_lost_answer_to_keeping_is_settled_from_the_account(tmp_path, service, stored):
    posts, answers, _ = service
    create_voice(tmp_path, SPEC)
    good = answers["text-to-voice"]
    answers["text-to-voice"] = lambda: httpx.Response(502)
    with pytest.raises(UnknownSubmission, match="voice-keep again"):
        keep_voice(tmp_path, "smith-v1", 2)
    waiting = show_voice(tmp_path, "smith-v1")
    assert waiting["state"] == "keep_unknown" and waiting["unresolved"]["http_status"] == 502
    for unclear in (httpx.Response(503, json={}), httpx.Response(200, text="<html>"), httpx.Response(200, json={}),
                    httpx.Response(400, json={"detail": {"code": "other", "message": "not voice_not_found"}})):
        answers["stored"] = lambda unclear=unclear: unclear
        with pytest.raises(UnknownSubmission, match="could not be read"):
            keep_voice(tmp_path, "smith-v1", 2)
    with pytest.raises(ValueError, match="already chosen"):
        keep_voice(tmp_path, "smith-v1", 1)
    assert len(posts) == 2
    answers["text-to-voice"] = good
    answers["stored"] = lambda: httpx.Response(200, json={"voice_id": "generated2"}) if stored else httpx.Response(
        400, json={"detail": {"code": "voice_not_found"}})
    kept = keep_voice(tmp_path, "smith-v1", 2)
    assert kept["voice_id"] == ("generated2" if stored else VOICE) and len(posts) == (2 if stored else 3)


@pytest.mark.parametrize("receipt", ["remote.json", "keep.json"])
def test_a_run_that_stopped_after_saving_the_answer_continues_without_a_post(tmp_path, service, receipt):
    posts, _, _ = service
    create_voice(tmp_path, SPEC)
    directory = tmp_path / ".assets/voices/smith-v1"
    if receipt == "keep.json":
        keep_voice(tmp_path, "smith-v1", 2)
        (directory / "manifest.json").unlink()
    else:
        (directory / "preview-1.mp3").unlink()
    saved = read_json(directory / receipt)
    del saved["response_sha256"]
    write_json(directory / receipt, {**saved, "state": "submitting"})
    sent = len(posts)
    assert len(create_voice(tmp_path, SPEC)["previews"]) == 3 and len(posts) == sent
    if receipt == "keep.json":
        assert keep_voice(tmp_path, "smith-v1", 2)["voice_id"] == VOICE and len(posts) == sent
    answer = directory / receipt.replace(".json", "-response.json")
    write_json(answer, {**read_json(answer), "changed": True})
    with pytest.raises(ValueError, match="response changed"):
        keep_voice(tmp_path, "smith-v1", 2)


def test_a_changed_record_or_name_is_noticed(tmp_path, service):
    create_voice(tmp_path, SPEC)
    keep_voice(tmp_path, "smith-v1", 2)
    path = tmp_path / ".assets/voices/smith-v1/manifest.json"
    write_json(path, {**read_json(path), "kept_preview": 1})
    with pytest.raises(ValueError, match="differs"):
        show_voice(tmp_path, "smith-v1")
    with pytest.raises(ValueError, match="name of the voice request"):
        keep_voice(tmp_path, "SMITH-v1", 2)
    with pytest.raises(ValueError, match='"provider"'):
        plan_voice(tmp_path, {"name": "witch", "display_name": "마녀", "prompt": "An old witch"})


def test_limits_are_checked_before_paying_or_using_a_slot(tmp_path, service, monkeypatch):
    posts, _, account = service
    account["character_count"] = 4990
    with pytest.raises(ValueError, match="credits"):
        create_voice(tmp_path, SPEC)
    account["character_count"] = 0
    create_voice(tmp_path, SPEC)
    account["voice_slots_used"] = 30
    with pytest.raises(ValueError, match="30 voice slots"):
        keep_voice(tmp_path, "smith-v1", 1)
    assert len(posts) == 1
    monkeypatch.delenv("ELEVENLABS_API_KEY")
    assert not plan_voice(tmp_path, {**SPEC, "name": "other"})["ready"]
