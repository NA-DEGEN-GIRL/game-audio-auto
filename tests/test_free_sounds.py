import hashlib
import io
import json
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from game_audio import cli, free_sounds
from game_audio.jobs import submit, verify_manifest
from game_audio.models import EditRequest, Origin, Settings
from game_audio.storage import read_json

ON = Settings()


def tone(seconds=0.3, silence=0.2, level=0.5, tail=0.2, channels=1):
    sr = 48000
    time = np.arange(round(seconds * sr)) / sr
    sound = level * np.sin(2 * np.pi * 300 * time) * np.linspace(1, 0.05, len(time))
    data = np.concatenate((np.zeros(round(silence * sr)), sound, np.zeros(round(tail * sr))))
    target = io.BytesIO()
    sf.write(target, np.repeat(data[:, None], channels, axis=1), sr, format="WAV", subtype="PCM_16")
    return target.getvalue()


@pytest.fixture
def network(monkeypatch):
    """Three tiny collections instead of GitHub; no test reaches the real one."""
    files = {f"packs/steps/step_stone_{x}.wav": tone(level=0.1 * x, channels=2) for x in (1, 2, 3)}
    files |= {"packs/steps/step_stone_1.ogg": b"same sound, other format",
              "sounds/plinkfx/step-stone-1.wav": tone(level=0.31), "packs/Impact 1_s06.wav": tone(level=0.32),
              "packs/Impact 2_s06.wav": tone(level=0.33)}
    oga = {"stone pack/stone-step.wav": tone(level=0.4), "stone pack/copy/step_stone_1.wav":
           files["packs/steps/step_stone_1.wav"], "stone pack/readme.txt": b"text",
           "bells/flac/bell1.flac": b"1", "bells/OGG/bell1.ogg": b"2", "top.wav": b"not in a folder"}

    def sha(data):
        return hashlib.sha256(data).hexdigest()

    first = next(iter(free_sounds.OPENGAMEART))
    pages = {
        "CATALOG.csv": "path,source,category,duration_s,sample_rate,channels,format,sha256,duplicates_removed\n"
        + "".join(f"{p},kit,x,0.7,48000,2,pcm,{sha(d)},\n" for p, d in files.items()),
        "manifest.json": json.dumps({"samples": [{"file": "FEETHmn_ShoeStone_OS_01.wav"}, {"file": "RAIN_City_01.wav"}]}),
        "index/RAIN.json": json.dumps({"license": "CC-BY-4.0", "attribution": "Rain by Somebody", "sounds": []}),
        "index/FEET.json": json.dumps({"license": "CC-BY-4.0", "attribution": "Steps by Somebody", "sounds": [
            {"id": "FEETHmn_ShoeStone", "summary": "Use for: a step on stone", "keywords": ["walk"],
             "classification": {"loop": False}, "takes": [{"file": "FEETHmn_ShoeStone_OS_01.wav", "duration_s": 0.2}]}]}),
        "ogg/FEETHmn_ShoeStone_OS_01.ogg": tone(),
    }
    calls = []

    def get(_, address):
        calls.append(address)
        if address.endswith("MANIFEST.tsv"):
            rows = oga if f"/{first.split('/')[1]}/" in address else {}
            return ("path\tbytes\tsha256\tmd5\tsource\n"
                    + "".join(f"{p}\t{len(d)}\t{sha(d)}\t\tx\n" for p, d in rows.items())).encode()
        found = [d for p, d in (pages | files | {p.replace(" ", "%20"): d for p, d in (files | oga).items()}).items()
                 if address.endswith("/" + p)]
        return found[0].encode() if isinstance(found[0], str) else found[0]

    monkeypatch.setattr(free_sounds, "_get", get)
    return calls


def find(root, *words, **options):
    return free_sounds.search(root, ON, words, **options)["results"]


def test_search_groups_takes_drops_doubles_and_puts_synthesized_sounds_last(tmp_path, network):
    results = find(tmp_path, "step,footstep", "stone")
    assert [(x["first"], x["takes"]) for x in results] == [
        ("packs/steps/step_stone_1.wav", 3), ("stone pack/stone-step.wav", 1), ("sounds/plinkfx/step-stone-1.wav", 1)]
    assert results[2]["note"] and "note" not in results[0]
    assert find(tmp_path, "impact")[0]["takes"] == 2
    assert [x["first"] for x in find(tmp_path, "bell")] == ["bells/flac/bell1.flac"]
    assert find(tmp_path, "steps", min_takes=3)[0]["id"] == results[0]["id"]
    assert not find(tmp_path, "stone", without="step") and not find(tmp_path, "dragon")
    assert len([x for x in network if x.endswith("CATALOG.csv")]) == 1  # The list is fetched once.
    with pytest.raises(ValueError, match="English words"):
        find(tmp_path, "발소리")


def test_sounds_that_need_a_credit_line_show_only_on_request(tmp_path, network):
    hidden = free_sounds.search(tmp_path, ON, ["step", "stone"])
    assert all(x["license"] == "CC0-1.0" for x in hidden["results"]) and hidden["sets_needing_credit"].startswith("1 ")
    shown = [x for x in find(tmp_path, "step", "stone", with_credit=True) if x.get("credit")]
    assert shown[0]["credit"] == "Steps by Somebody"
    with pytest.raises(ValueError, match="credit line"):
        Origin(url="https://example.org/a.wav", license="CC BY 4.0")


def test_get_measures_and_writes_neutral_listening_copies(tmp_path, network):
    identity = find(tmp_path, "step", "stone")[0]["id"]
    report = free_sounds.get(tmp_path, ON, identity, "1,3", tmp_path / "listen")
    assert [x["take"] for x in report["takes"]] == [1, 3]
    first = report["takes"][0]
    assert first["sound_from"] == pytest.approx(0.2, abs=0.01) and first["sound_to"] == pytest.approx(0.5, abs=0.01)
    assert "get going" in first["notes"][0]
    copies = [Path(x["listening_copy"]) for x in report["takes"]]
    assert "step" not in copies[0].name
    assert [np.abs(sf.read(x)[0]).max() for x in copies] == pytest.approx([10 ** (-3 / 20)] * 2, abs=0.01)
    count = len(network)
    free_sounds.get(tmp_path, ON, identity, "1")
    assert len(network) == count  # The saved copy is used.
    Path(first["file"]).write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed"):
        free_sounds.get(tmp_path, ON, identity, "1")
    for wrong in ("4", "0", "2-1", "a"):
        with pytest.raises(ValueError):
            free_sounds.get(tmp_path, ON, identity, wrong)


def test_a_file_that_differs_from_the_list_is_refused(tmp_path, network, monkeypatch):
    identity = find(tmp_path, "step", "stone")[0]["id"]
    monkeypatch.setattr(free_sounds, "_get", lambda *_: b"something else")
    with pytest.raises(ValueError, match="differs from the list"):
        free_sounds.get(tmp_path, ON, identity, "1")
    assert not list((tmp_path / ".runtime/free-sounds").glob("files/*"))


def test_import_trims_keeps_the_balance_of_the_set_and_records_the_origin(tmp_path, network):
    identity = find(tmp_path, "step", "stone")[0]["id"]
    result = free_sounds.bring_in(tmp_path, ON, identity, "step_stone", takes="1-3", trim=True, peak_db=-6, channels="mono",
                                  max_voices=3, cooldown_ms=120)
    assert result["status"] == "completed" and [x["name"] for x in result["sounds"]] == [
        "step_stone_01", "step_stone_02", "step_stone_03"]
    peaks = []
    for item in result["sounds"]:
        data, sr = sf.read(item["master"], always_2d=True)
        peaks.append(20 * np.log10(np.abs(data).max()))
        assert data.shape[1] == 1 and 0.3 <= len(data) / sr <= 0.34
        manifest = verify_manifest(Path(item["revision"]))
        assert manifest["operation"] == "edit" and manifest["origin"]["license"] == "CC0-1.0"
        assert manifest["origin"]["url"].endswith(f"step_stone_{item['name'][-1]}.wav")
        assert manifest["generator"]["provider"] == "free_sound"
        assert (manifest["playback"]["max_voices"], manifest["playback"]["cooldown_ms"]) == (3, 120)
    assert peaks[2] == pytest.approx(-6, abs=0.1)
    assert peaks[2] - peaks[0] == pytest.approx(20 * np.log10(3), abs=0.2)  # One gain, not one per file.


def test_plain_import_and_later_edits_keep_the_credit_line(tmp_path, network):
    identity = next(x for x in find(tmp_path, "step", "stone", with_credit=True) if x.get("credit"))["id"]
    result = free_sounds.bring_in(tmp_path, ON, identity, "step")
    assert result["credit"] == "Steps by Somebody" and result["sounds"][0]["name"] == "step"
    child = submit(tmp_path, "edit", EditRequest(name="step", source=result["sounds"][0]["master"], gain_db=-3))
    again = submit(tmp_path, "edit", EditRequest(name="step", source=child["revision"] + "/take-001/master.wav"))
    assert read_json(Path(again["revision"]) / "manifest.json")["origin"]["credit"] == "Steps by Somebody"


def test_only_local_uses_saved_files_and_downloads_nothing(tmp_path, network):
    local = Settings(mode="only_local")
    with pytest.raises(ValueError, match="only_local"):
        free_sounds.search(tmp_path, local, ["step"])
    assert not network
    identity = find(tmp_path, "step", "stone")[0]["id"]
    free_sounds.get(tmp_path, ON, identity, "1")
    assert free_sounds.get(tmp_path, local, identity, "1")["takes"]
    with pytest.raises(ValueError, match="only_local"):
        free_sounds.get(tmp_path, local, identity, "2")


def test_commands_reach_the_functions(tmp_path, network):
    def run(*arguments):
        return cli.execute(cli.parser().parse_args(["--root", str(tmp_path), *arguments]))

    identity = run("free-search", "step,footstep", "stone", "--min-takes", "3")["results"][0]["id"]
    assert run("free-get", identity, "--takes", "1", "--output", "listen")["takes"][0]["listening_copy"].startswith(
        str(tmp_path.resolve() / "listen"))
    assert run("free-import", identity, "--name", "a", "--trim")["status"] == "completed"
    with pytest.raises(ValueError, match="peak-db"):
        run("free-import", identity, "--name", "a", "--peak-db", "0")
