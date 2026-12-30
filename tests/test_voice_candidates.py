import importlib
import json
from pathlib import Path

import pytest
from test_elevenlabs_voices import SPEC, service  # noqa: F401 - fixture

import game_audio.character_voices as voices
from game_audio.elevenlabs_voices import keep_voice


@pytest.fixture
def page(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[1] / "scripts"))
    module = importlib.import_module("voice_candidates")
    levels = {"preview-1.mp3": -17.0, "preview-2.mp3": -25.0, "preview-3.mp3": -23.5}
    monkeypatch.setattr(module, "loudness", lambda path, ffmpeg: {"integrated_lufs": levels[path.name]})
    return module


def test_each_candidate_has_one_label_on_the_page(tmp_path, page, service):  # noqa: F811
    for name, character in (("smith-a", "대장장이"), ("witch-a", "마녀"), ("smith-b", "대장장이")):
        voices.create_voice(tmp_path, {**SPEC, "name": name, "display_name": character})
    keep_voice(tmp_path, "smith-b", 2)
    voices.decide_voice(tmp_path, "smith-b", "trial", "agent", "dry and heavy")
    catalog = page.build_catalog(tmp_path, ["smith-a", "witch-a", "smith-b"])
    assert [(c["character"], [(d["letter"], d["name"], d["stored"]) for d in c["designs"]])
            for c in catalog["cast"]] == [("대장장이", [("A", "smith-a", None), ("C", "smith-b", "C2")]),
                                          ("마녀", [("B", "witch-a", None)])]
    assert catalog["cast"][0]["designs"][1]["choice"]["status"] == "trial"
    assert [(t["id"], t["original"], t["gain_db"]) for t in catalog["tracks"][:3]] == [
        ("A1", "smith-a/preview-1.mp3", -6.0), ("A2", "smith-a/preview-2.mp3", 0), ("A3", "smith-a/preview-3.mp3", 0)]
    assert str(tmp_path) not in json.dumps(catalog)
    for wrong in (["smith-a", "smith-a"], ["missing"], ["smith-a", "smith-a/"]):
        with pytest.raises((ValueError, FileNotFoundError)):
            page.build_catalog(tmp_path, wrong)


def test_unmeasured_loudness_is_left_out_instead_of_guessed(tmp_path, page, service, monkeypatch):  # noqa: F811
    voices.create_voice(tmp_path, SPEC)

    def missing(path, ffmpeg):
        raise ValueError("FFmpeg is required")
    monkeypatch.setattr(page, "loudness", missing)
    assert {t["gain_db"] for t in page.build_catalog(tmp_path, ["smith-v1"])["tracks"]} == {None}
