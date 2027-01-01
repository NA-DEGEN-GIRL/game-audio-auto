import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
import soundfile as sf

from game_audio import jobs
from game_audio.jobs import get_job, record_review, run_job, saved_raw, submit, verify_manifest
from game_audio.models import EditRequest, GenerateRequest, ImportRequest, Review
from game_audio.storage import digest, job_path, read_json, write_json


def test_plugin_import_and_edit_preserve_source_parent_and_reviews(tmp_path, fixture_audio):
    result = submit(tmp_path, "import", ImportRequest(
        name="forest", source=str(fixture_audio), kind="music", provider="stable_audio", model="small-music",
        transport="plugin", purpose="exploration", playback={"intent": "loop", "sync_anchor_seconds": 0.1}))
    assert result["status"] == "completed"
    parent = Path(result["revision"])
    original = verify_manifest(parent)
    original_hash = digest(parent / "manifest.json")
    source = parent / original["takes"][0]["file"]
    child_job = submit(tmp_path, "edit", EditRequest(name="forest", source=str(source),
                                                    start_seconds=0.1, gain_db=-3))
    assert child_job["status"] == "completed"
    child = Path(child_job["revision"])
    edited = verify_manifest(child)
    assert child != parent and edited["parent"]["revision"] == str(parent)
    assert edited["generator"]["model"] == "small-music" and edited["kind"] == "music"
    assert edited["playback"]["intent"] == "loop" and edited["playback"]["sync_anchor_seconds"] is None
    assert digest(parent / "manifest.json") == original_hash
    assert digest(fixture_audio) == original["source"]["sha256"]
    assert read_json(child / edited["takes"][0]["review_file"])["listening"] == "unreviewed"
    assert run_job(tmp_path, child_job["id"])["status"] == "completed"


def test_hub_sound_import_keeps_its_route_and_nonce(tmp_path, fixture_audio):
    result = submit(tmp_path, "import", ImportRequest(
        name="slash", source=str(fixture_audio), kind="sfx", provider="openai_sound", model="openai-sound",
        transport="hub", request_id="nonce-1", prompt="A fast blade whoosh"))
    manifest = verify_manifest(Path(result["revision"]))
    assert manifest["generator"] == {"provider": "openai_sound", "model": "openai-sound", "transport": "hub"}
    assert manifest["takes"][0]["provenance"]["request_id"] == "nonce-1"


def test_every_delivery_has_an_ogg_copy_of_identical_length(tmp_path, fixture_audio):
    imported = submit(tmp_path, "import", ImportRequest(name="rain", source=str(fixture_audio), kind="ambience"))
    source = Path(imported["revision"]) / "take-001/master.wav"
    looped = submit(tmp_path, "edit", EditRequest(name="rain", source=str(source), start_seconds=0.0123,
                                                  end_seconds=0.9, loop_crossfade_seconds=0.1,
                                                  export={"sample_rate": 22050, "channels": "mono"}))
    for job in (imported, looped):
        revision = Path(job["revision"])
        take = verify_manifest(revision)["takes"][0]
        wav, ogg = sf.info(revision / take["file"]), sf.info(revision / take["ogg"]["file"])
        assert (ogg.format, ogg.subtype) == ("OGG", "VORBIS") and "warnings" not in job
        assert (ogg.frames, ogg.samplerate, ogg.channels) == (wav.frames, wav.samplerate, wav.channels)
        assert take["ogg"]["bytes"] < (revision / take["file"]).stat().st_size
    copy = revision / take["ogg"]["file"]
    copy.write_bytes(copy.read_bytes() + b"x")
    with pytest.raises(ValueError, match="OGG copy changed"):
        verify_manifest(revision)


def test_revisions_from_before_the_ogg_copy_still_verify(tmp_path, fixture_audio):
    job = submit(tmp_path, "import", ImportRequest(name="old", source=str(fixture_audio), kind="sfx"))
    revision = Path(job["revision"])
    manifest = read_json(revision / "manifest.json")
    (revision / manifest["takes"][0].pop("ogg")["file"]).unlink()
    write_json(revision / "manifest.json", manifest)
    assert verify_manifest(revision) == manifest


def test_failed_ogg_copy_keeps_the_finished_wav_and_says_so(tmp_path, fixture_audio, monkeypatch):
    def no_encoder(master, output, ffmpeg=None):
        output.write_bytes(b"partial")
        raise ValueError("FFmpeg failed: Unknown encoder 'libvorbis'")

    monkeypatch.setattr(jobs, "export_ogg", no_encoder)
    job = submit(tmp_path, "import", ImportRequest(name="hit", source=str(fixture_audio), kind="sfx"))
    revision = Path(job["revision"])
    take = verify_manifest(revision)["takes"][0]
    assert job["status"] == "completed" and (revision / take["file"]).is_file()
    assert take["ogg"]["file"] is None and not (revision / "take-001/master.ogg").exists()
    assert len(job["warnings"]) == 1 and "libvorbis" in job["warnings"][0]


def test_review_requires_observed_ranges_and_rejects_wrong_revision(tmp_path, fixture_audio):
    result = submit(tmp_path, "import", ImportRequest(name="audio", source=str(fixture_audio), kind="sfx"))
    revision = Path(result["revision"])
    take = verify_manifest(revision)["takes"][0]
    with pytest.raises(ValueError, match="actual method"):
        Review(audio_sha256=take["sha256"], listening="pass")
    with pytest.raises(ValueError, match="does not match"):
        record_review(revision, 1, Review(audio_sha256="0" * 64))
    with pytest.raises(ValueError, match="exceeds"):
        record_review(revision, 1, Review(audio_sha256=take["sha256"], listening="pass",
                                         method="test validator only", listened_ranges_seconds=[(0, 2)]))


def test_failed_edit_keeps_partial_out_of_completed_library(tmp_path, fixture_audio):
    job = submit(tmp_path, "edit", EditRequest(name="bad", source=str(fixture_audio), start_seconds=2))
    assert job["status"] == "failed"
    revision = Path(job["revision"])
    assert not (revision / "manifest.json").exists()
    assert Path(job["source"]["snapshot"]).is_file()


def test_downloaded_provider_output_recovers_without_key_or_second_post(tmp_path, fixture_audio):
    revision = tmp_path / ".assets/audio/recover/r1"
    take = revision / "take-001"
    take.mkdir(parents=True)
    import shutil
    raw = take / "provider.wav"
    shutil.copy2(fixture_audio, raw)
    write_json(take / "remote.json", {"state": "downloaded", "file": raw.name,
                                      "sha256": digest(raw), "model": "eleven_text_to_sound_v2"})
    request = GenerateRequest(name="recover", kind="sfx", prompt="A recovered sound", duration_seconds=1)
    job_id = "j" + "a" * 24
    write_json(revision / "request.json", request.model_dump())
    write_json(job_path(tmp_path, job_id), {"id": job_id, "status": "failed", "revision": str(revision),
               "request": request.model_dump(), "operation": "generate", "completed_takes": 0,
               "selection": {"provider": "elevenlabs", "model": "eleven_text_to_sound_v2"}})
    assert run_job(tmp_path, job_id)["status"] == "completed"
    assert saved_raw(take, "remote.json")[0] == raw
    assert verify_manifest(revision)["takes"][0]["provenance"]["sha256"] == digest(raw)


def test_paid_take_above_full_scale_is_finished_with_the_takes_after_it(tmp_path, monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-only-key")
    job = jobs.prepare_job(tmp_path, "generate", GenerateRequest(
        name="coins", kind="sfx", provider="elevenlabs", prompt="Coins", duration_seconds=1, variants=2))
    for number, level in ((1, 1.2), (2, 0.5)):
        raw = Path(job["revision"]) / f"take-{number:03}/provider.wav"
        raw.parent.mkdir()
        sf.write(raw, [0, level, -level, 0], 48000, subtype="FLOAT")
        write_json(raw.with_name("remote.json"), {"state": "downloaded", "file": raw.name, "sha256": digest(raw)})
    write_json(job_path(tmp_path, job["id"]), {**job, "status": "failed"})  # As older versions left it.
    result = run_job(tmp_path, job["id"])
    assert result["status"] == "completed" and result["completed_takes"] == 2
    first, second = (take["analysis"] for take in verify_manifest(Path(result["revision"]))["takes"])
    assert first["headroom_gain_db"] < -1.6 and "headroom_gain_db" not in second
    assert len(result["warnings"]) == 1 and "take-001" in result["warnings"][0]


def test_unfinished_job_of_a_removed_local_model_stops_with_advice(tmp_path):
    revision = tmp_path / ".assets/audio/old/r1"
    request = {**GenerateRequest(name="old", kind="sfx", prompt="A door", duration_seconds=1).model_dump(),
               "provider": "stable_audio", "speaker": "Sohee", "steps": None}
    job_id = "j" + "b" * 24
    write_json(revision / "request.json", request)
    write_json(job_path(tmp_path, job_id), {"id": job_id, "status": "failed", "revision": str(revision),
               "request": request, "operation": "generate", "completed_takes": 0,
               "selection": {"provider": "stable_audio", "model": "small-sfx"}})
    result = run_job(tmp_path, job_id)
    assert result["status"] == "failed" and "no longer runs" in result["error"]["message"]


def test_async_worker_finishes_and_can_be_queried(tmp_path, fixture_audio):
    job = submit(tmp_path, "edit", EditRequest(name="background", source=str(fixture_audio), gain_db=-3),
                 background=True)
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        result = get_job(tmp_path, job["id"])
        if result["status"] in ("completed", "failed"):
            break
        time.sleep(0.1)
    assert result["status"] == "completed", result
    assert verify_manifest(Path(result["revision"]))["takes"]


@pytest.mark.skipif(os.name != "nt", reason="Only Windows refuses to replace a file that is being read")
def test_record_is_written_although_someone_is_reading_it(tmp_path):
    path = tmp_path / "job.json"
    write_json(path, {"status": "running"})
    reader = path.open()
    threading.Timer(0.2, reader.close).start()
    write_json(path, {"status": "completed"})
    assert read_json(path) == {"status": "completed"} and [x.name for x in tmp_path.iterdir()] == ["job.json"]


def test_skill_wrapper_resolves_runtime_from_another_working_directory(tmp_path):
    root = Path(__file__).resolve().parents[1]
    wrapper = root / ".agents/skills/game-audio/scripts/audioctl.py"
    environment = os.environ.copy()
    environment["PYTHONUTF8"] = "1"
    result = subprocess.run([sys.executable, str(wrapper), "--help"], cwd=tmp_path, env=environment,
                            capture_output=True, text=True, encoding="utf-8", check=False)
    assert result.returncode == 0 and "finish-dialogue" in result.stdout


def test_balance_is_not_read_again_for_every_take(tmp_path, monkeypatch):
    clock, reads, left = [1000.0], [], [100]
    monkeypatch.setattr(jobs.time, "time", lambda: clock[0])

    class Client:
        def account(self):
            reads.append(clock[0])
            return {"credits_remaining": left[0]}

    def before(estimate):
        return jobs._balance(tmp_path, Client(), estimate)["credits_remaining"]

    assert [before(40), before(40)] == [100, 60] and len(reads) == 1
    left[0] = 30  # The saved reading covers 20 more: a dearer take asks the service, which knows the real balance.
    assert before(40) == 30 and len(reads) == 2
    left[0] = 90
    assert before(10) == 90 and before(10) == 80 and len(reads) == 3
    clock[0] += 301
    assert before(10) == 90 and len(reads) == 4
    assert before(None) == 90 and before(None) == 90 and len(reads) == 6
