"""Read-only loopback page to compare voice candidates by ear. The choice itself is told to the agent."""

import argparse
import json
import re
import tempfile
from http.server import ThreadingHTTPServer
from pathlib import Path

from serve_comparison import make_handler

from game_audio.character_voices import show_voice
from game_audio.config import load_settings
from game_audio.dialogue_finishing import loudness
from game_audio.elevenlabs_voices import NAME
from game_audio.storage import read_json, write_json

LEVEL = -23  # LUFS. Louder candidates are turned down to it, so that loudness does not decide; none is raised.


def build_catalog(root, names, ffmpeg=None):
    """Candidates by character. The letter of a design is unique on the page, so "B2" names one candidate."""
    base = root / ".assets/voices"
    if len(names) > 26 or len(set(names)) != len(names) or not all(re.fullmatch(NAME, name) for name in names):
        raise ValueError("Give the name of each voice request once, such as smith-v1, at most 26 on one page")
    cast, tracks = {}, []
    for letter, name in zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", names, strict=False):
        voice = show_voice(root, name)
        request = read_json(base / name / "request.json")["request"]
        samples = [(str(p["preview"]), Path(p["path"]).name) for p in voice.get("previews", [])]
        if "sample_audio" in voice:  # Gemini: one sample instead of previews, and none for a refused design
            samples = [("", Path(voice["sample_audio"]["path"]).name)]
        if not samples:
            raise ValueError(f"{name} has no candidates to hear; see voice-show")
        takes = []
        for number, file in samples:
            try:
                level = loudness(base / name / file, ffmpeg)["integrated_lufs"]
            except ValueError:
                level = None
            takes.append(letter + number)
            tracks.append({"id": letter + number, "original": f"{name}/{file}",
                           "gain_db": None if level is None else round(min(0, LEVEL - level), 2)})
        cast.setdefault(request["display_name"], []).append({
            "letter": letter, "name": name, "description": request["prompt"], "text": request.get("preview_text"),
            "takes": takes, "stored": f"{letter}{voice.get('kept_preview', '')}" if voice.get("voice_id") else None,
            "choice": voice.get("choice")})
    return {"cast": [{"character": key, "designs": value} for key, value in cast.items()], "tracks": tracks}


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="+", metavar="NAME", help="Voice requests; equal display names form one character")
    parser.add_argument("--port", type=int, default=0, help="Default: any free port")
    args = parser.parse_args()
    catalog = build_catalog(root, args.names, load_settings(root).ffmpeg)
    with tempfile.TemporaryDirectory(prefix="voice-candidates-") as folder:
        saved = Path(folder) / "catalog.json"
        write_json(saved, catalog)
        server = ThreadingHTTPServer(("127.0.0.1", args.port),
                                     make_handler(root / "web/voices", root / ".assets/voices", saved))
        print(json.dumps({"url": f"http://127.0.0.1:{server.server_port}/",
                          "candidates": {track["id"]: track["original"] for track in catalog["tracks"]}},
                         ensure_ascii=False, indent=2), flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
