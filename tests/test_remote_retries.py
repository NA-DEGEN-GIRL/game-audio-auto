import base64
import io
import wave
from pathlib import Path

import httpx
import pytest

from game_audio import remote_retries
from game_audio.config import plan
from game_audio.elevenlabs import ElevenLabs, UnknownSubmission
from game_audio.gemini import Gemini, recover_saved
from game_audio.jobs import run_job, submit
from game_audio.models import GenerateRequest, Settings
from game_audio.storage import read_json, write_json


def success(provider):
    if provider == "elevenlabs":
        return httpx.Response(200, content=b"mock-audio", headers={"request-id": "success"})
    stream = io.BytesIO()
    with wave.open(stream, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(24000)
        wav.writeframes(b"\0\0" * 2400)
    return httpx.Response(200, json={"id": "completed-interaction", "model": "gemini-3.8-flash-tts",
        "status": "completed", "steps": [{"type": "model_output", "content": [{"type": "audio",
            "mime_type": "audio/wav", "data": base64.b64encode(stream.getvalue()).decode()}]}]})


@pytest.fixture(params=["gemini", "elevenlabs"])
def adapter(request, tmp_path, monkeypatch):
    provider = request.param
    monkeypatch.setenv("GEMINI_API_KEY", "test-secret")
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-secret")
    waits = []
    monkeypatch.setattr(remote_retries.time, "sleep", waits.append)
    spec = GenerateRequest(name="boss", kind="dialogue", provider=provider, voice_id="Kore", prompt="물러서라.",
                           dialogue_processing="none")
    model = "gemini-3.8-flash-tts" if provider == "gemini" else "eleven_v3"
    selected = {"model": model}
    clients = []

    def client(handler):
        cls = Gemini if provider == "gemini" else ElevenLabs
        result = cls(tmp_path, Settings(), transport=httpx.MockTransport(handler))
        clients.append(result)
        return result

    def generate(instance, override=None):
        args = (override or spec, selected, tmp_path)
        return instance.generate(*args) if provider == "gemini" else instance.generate(*args, "mp3_44100_128")

    yield provider, spec, waits, client, generate
    for item in clients:
        item.close()


@pytest.mark.parametrize("statuses", [(500, 200), (503, 502, 200), (504, 200), (429, 200)])
def test_transient_failures_retry_same_request_and_preserve_attempts(adapter, tmp_path, statuses):
    provider, _spec, waits, client, generate = adapter
    sent = []

    def handler(req):
        sent.append((req.url, req.content))
        receipt = read_json(tmp_path / "remote.json")
        assert receipt["remote_posts"] == len(sent) and receipt["state"] == "submitting"
        status = statuses[len(sent) - 1]
        return success(provider) if status == 200 else httpx.Response(status, json={
            "error": {"code": "rate_limit_exceeded" if status == 429 else "api_error",
                      "message": "test-secret must not leak"}}, headers={"retry-after": "3"})

    instance = client(handler)
    raw, receipt = generate(instance)
    assert raw.is_file() and receipt["state"] == "downloaded"
    assert receipt["remote_posts"] == len(statuses) and len(receipt["attempts"]) == len(statuses)
    assert all(item == sent[0] for item in sent)
    assert [a["http_status"] for a in receipt["attempts"]] == list(statuses)
    assert len(waits) == len(statuses) - 1 and all(2.8 <= wait <= 4.1 for wait in waits)
    assert "test-secret" not in (tmp_path / "remote.json").read_text()
    assert generate(instance)[0] == raw and len(sent) == len(statuses)


@pytest.mark.parametrize("max_retries", [0, 2])
def test_exhausted_retries_cannot_be_reset_by_resume(adapter, tmp_path, max_retries):
    _provider, spec, _waits, client, generate = adapter
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(500, json={"error": {"code": "api_error"}})

    instance = client(handler)
    bounded = spec.model_copy(update={"max_retries": max_retries})
    with pytest.raises(ValueError, match="retry limit"):
        generate(instance, bounded)
    assert len(calls) == max_retries + 1
    with pytest.raises(ValueError, match="retry limit"):
        generate(instance, spec.model_copy(update={"max_retries": 5}))
    assert len(calls) == max_retries + 1
    assert read_json(tmp_path / "remote.json")["remote_posts"] == len(calls)


@pytest.mark.parametrize("status,code", [(400, None), (401, None), (403, None), (422, None),
                                        (429, "quota_exceeded"), (402, "payment_required"), (501, None)])
def test_permanent_errors_never_loop(adapter, tmp_path, status, code):
    _provider, _spec, waits, client, generate = adapter
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(status, json={"error": {"code": code}})

    instance = client(handler)
    with pytest.raises(ValueError, match=f"HTTP {status}"):
        generate(instance)
    with pytest.raises(UnknownSubmission):
        generate(instance)
    assert len(calls) == 1 and not waits


def test_lost_response_after_transient_failure_never_reposts(adapter, tmp_path):
    _provider, _spec, _waits, client, generate = adapter
    calls = []

    def handler(req):
        calls.append(req)
        if len(calls) == 1:
            return httpx.Response(500)
        raise httpx.ReadTimeout("test-secret", request=req)

    instance = client(handler)
    with pytest.raises(UnknownSubmission):
        generate(instance)
    with pytest.raises(UnknownSubmission):
        generate(instance)
    record = read_json(tmp_path / "remote.json")
    assert len(calls) == 2 and record["state"] == "unknown"
    assert record.get("http_status") is None and record["attempts"][0]["http_status"] == 500


def test_long_retry_after_preserves_budget_and_cooldown(adapter, tmp_path):
    _provider, _spec, waits, client, generate = adapter
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(429, headers={"retry-after": "120"})

    instance = client(handler)
    with pytest.raises(ValueError, match="cooldown"):
        generate(instance)
    with pytest.raises(ValueError, match="cooldown"):
        generate(instance)
    assert len(calls) == 1 and not waits


def test_interrupted_backoff_resumes_same_budget_and_refuses_changed_prompt(adapter, tmp_path, monkeypatch):
    provider, spec, waits, client, generate = adapter
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(500) if len(calls) == 1 else success(provider)

    def interrupt(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(remote_retries.time, "sleep", interrupt)
    instance = client(handler)
    with pytest.raises(KeyboardInterrupt):
        generate(instance)
    with pytest.raises(ValueError, match="exact request"):
        generate(instance, spec.model_copy(update={"prompt": "different"}))
    monkeypatch.setattr(remote_retries.time, "sleep", waits.append)
    assert generate(instance)[1]["remote_posts"] == 2 and len(calls) == 2


def test_job_resumes_legacy_http500_receipt_without_regenerating_successful_take(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-secret")
    monkeypatch.setattr(remote_retries.time, "sleep", lambda _: None)
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(500) if len(calls) > 1 else success("gemini")

    monkeypatch.setattr("game_audio.jobs.Gemini", lambda root, settings: Gemini(
        root, settings, transport=httpx.MockTransport(handler)))
    spec = GenerateRequest(name="batch", kind="dialogue", provider="gemini", voice_id="Kore", prompt="test",
                           variants=2, dialogue_processing="none", max_retries=0)
    failed = submit(tmp_path, "generate", spec)
    assert failed["status"] == "failed" and len(calls) == 2
    # Model the old runtime: a saved HTTP 500 was unknown, with no retry policy/ledger.
    job_path = tmp_path / ".assets/jobs" / (failed["id"] + ".json")
    saved = read_json(job_path)
    saved["request"].pop("max_retries")
    write_json(job_path, saved)
    receipt = Path(failed["revision"]) / "take-002/remote.json"
    old = read_json(receipt)
    old.update(state="unknown")
    for key in ("attempts", "max_attempts", "retry_not_before"):
        old.pop(key, None)
    write_json(receipt, old)
    monkeypatch.setattr("game_audio.jobs.Gemini", lambda root, settings: Gemini(
        root, settings, transport=httpx.MockTransport(lambda req: success("gemini"))))
    resumed = run_job(tmp_path, failed["id"])
    assert resumed["status"] == "completed", resumed
    assert read_json(receipt)["remote_posts"] == 2
    first = read_json(Path(resumed["revision"]) / "take-001/remote.json")
    assert first["remote_posts"] == 1


def test_response_receipt_crash_after_retry_recovers_without_new_post(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-secret")
    monkeypatch.setattr(remote_retries.time, "sleep", lambda _: None)
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(500) if len(calls) == 1 else success("gemini")

    def interrupted_save(path, value):
        if value.get("state") == "response_received":
            raise KeyboardInterrupt
        write_json(path, value)

    monkeypatch.setattr(remote_retries, "write_json", interrupted_save)
    spec = GenerateRequest(name="boss", kind="dialogue", provider="gemini", voice_id="Kore", prompt="test")
    client = Gemini(tmp_path, Settings(), transport=httpx.MockTransport(handler))
    try:
        with pytest.raises(KeyboardInterrupt):
            client.generate(spec, {"model": "gemini-3.8-flash-tts"}, tmp_path)
        assert read_json(tmp_path / "remote.json")["remote_posts"] == 2
        assert recover_saved(tmp_path)[1]["state"] == "downloaded" and len(calls) == 2
    finally:
        client.close()


def test_credit_limit_compares_the_requested_takes_and_reports_the_worst_case(tmp_path, monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-secret")
    request = GenerateRequest(name="hit", kind="sfx", provider="elevenlabs", prompt="impact",
                              duration_seconds=1, max_credits=80)
    fits = plan(tmp_path, request, Settings())
    assert fits["ready"] and fits["estimated_credits"] == 40 and fits["estimated_max_credits"] == 120
    assert fits["max_remote_calls"] == 3 and fits["billed_share"] == 1
    assert not plan(tmp_path, request.model_copy(update={"variants": 3}), Settings())["ready"]


def test_estimate_learns_what_this_account_is_billed(tmp_path, monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-secret")

    def finished(number, model, text, cost):
        revision = tmp_path / f".assets/audio/line/r{number}"
        write_json(revision / "take-001/remote.json", {"model": model, "request": {"text": text}, **cost})
        write_json(tmp_path / f".assets/jobs/j{number}.json", {"revision": str(revision), "selection": {
            "provider": "elevenlabs", "model": model}})

    line = GenerateRequest(name="line", kind="dialogue", provider="elevenlabs", voice_id="a" * 20, prompt="가" * 45,
                           variants=3, max_credits=100)
    finished(1, "eleven_v3", "가" * 100, {"character-cost": "10"})  # Another model says nothing about this one.
    finished(2, "eleven_v4", "가" * 100, {})
    assert plan(tmp_path, line, Settings())["estimated_credits"] == 135
    finished(3, "eleven_v4", "가" * 100, {"character-cost": "27"})
    finished(4, "eleven_v4", "가" * 50, {"character-cost": "14"})
    learned = plan(tmp_path, line, Settings())
    assert learned["ready"] and learned["billed_share"] == 0.28 and learned["estimated_credits"] == 39


def test_no_attempt_is_sent_that_could_pass_the_credit_limit(tmp_path, monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-secret")
    monkeypatch.setattr(remote_retries.time, "sleep", lambda seconds: None)
    line = GenerateRequest(name="line", kind="dialogue", provider="elevenlabs", voice_id="a" * 20, prompt="가" * 40,
                           variants=2, max_credits=100)
    selected, calls = plan(tmp_path, line, Settings()), []
    answers = [httpx.Response(500), httpx.Response(200, content=b"mp3", headers={"character-cost": "11"})]

    def handler(req):
        calls.append(req)
        return answers[len(calls) - 1]

    client = ElevenLabs(tmp_path, Settings(), transport=httpx.MockTransport(handler))
    takes = [tmp_path / "revision" / f"take-{number:03}" for number in (1, 2, 3)]
    for take in takes:
        take.mkdir(parents=True)
    try:
        for take in takes[:1]:
            assert client.generate(line, selected, take, "mp3_44100_128")[1]["character-cost"] == "11"
        answers.append(httpx.Response(500))  # 40 unclear and 11 billed: one more attempt fits, a second does not.
        with pytest.raises(ValueError, match="max_credits"):
            client.generate(line, selected, takes[1], "mp3_44100_128")
        assert len(calls) == 3 and read_json(takes[1] / "remote.json")["state"] == "retryable_failure"
        with pytest.raises(ValueError, match="max_credits"):
            client.generate(line, selected, takes[2], "mp3_44100_128")
        assert len(calls) == 3 and not (takes[2] / "remote.json").exists()
    finally:
        client.close()
