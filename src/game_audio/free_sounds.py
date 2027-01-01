"""Find and fetch free recordings from three public collections on GitHub.

Each repository is pinned to one commit, so an address always leads to the same file. Nothing is uploaded.
The search knows only names and short descriptions; whether a file holds what its name says needs listening.
"""

import csv
import hashlib
import json
import re
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import httpx
import numpy as np
import soundfile as sf

from .audio import decode
from .models import EditRequest, Export, ImportRequest, Origin
from .storage import digest, read_json, write_json

RAW = "https://raw.githubusercontent.com/"
SFX_LIBRARY = ("Robj1925/free-sfx-library", "813cc8a0956de622a273504a2d173e1462894e3b")
OPENGAMEART = {
    "zuujis-cc0/opengameart-sound-effect": "ab006b44403a6a01cd85bfe149f324e6bd4c8a3f",
    "zuujis-cc0/opengameart-sound-effect-2": "83232b5d812fc452df6f71f1079203b2d8c8429d",
    "zuujis-cc0/opengameart-sound-effect-3": "3b62423ed6c29b2a5e173209edb3686f8dff6c18",
    "zuujis-cc0/opengameart-sound-effect-4": "6df21033da2d1ed12c6fcfc7e11adf124f33dbb5",
    "zuujis-cc0/opengameart-sound-effect-5": "4609618aef77a472b64e5036a92f2b8cdb23bc7b",
    "zuujis-cc0/opengameart-sound-effect-6": "b76336673acf60555705512a96937609958984ed",
    "zuujis-cc0/opengameart-sound-effect-7": "83a5630be9c463eda9cd0c0dd6b85acc35f1cbf9",
    "zuujis-cc0/opengameart-sound-effect-8": "f6a6985c6e6afd51e6219e77f01a789f82cc0c66",
    "zuujis-cc0/opengameart-sound-effect-9": "4c8ca812745b12d1bc4322097e7869a861de629e",
    "zuujis-cc0/opengameart-sound-effect-10": "538d3bddc49aa1df623de928267b7c7bcdfad7a6",
    "zuujis-cc0/opengameart-sound-effect-11": "a9b33a0416afc42cff1f4fbbe86b80396819818d",
    "zuujis-cc0/opengameart-sound-effect-12": "d599dc24f1c1be92bf43dd92205bcab18a6b9e3d",
}
META = ("facebookincubator/Meta-open-sound", "a35af6ccc89efbb119778d41d12db03ecafb3889")
META_PACK = "corpora/oculus-audio-pack/"
# Best first: a pack that holds one recording in several formats is listed once, in the best of them.
FORMATS = ("wav", "flac", "aif", "aiff", "au", "ogg", "oga", "m4a", "mp3")
# Made by code, not recorded. All six tried on 2027-01-01 were unconvincing, so these come last.
SYNTHESIZED = "sounds/plinkfx/"
INDEX_VERSION = 1  # Raise it when the grouping or the fields change.
MAX_BYTES = 100_000_000


def _get(client: httpx.Client, address: str) -> bytes:
    parts, size = [], 0
    try:
        with client.stream("GET", address) as response:
            response.raise_for_status()
            for part in response.iter_bytes():
                size += len(part)
                if size > MAX_BYTES:
                    raise ValueError(f"Larger than {MAX_BYTES // 1_000_000} MB, not downloaded: {address}")
                parts.append(part)
    except httpx.HTTPStatusError as error:
        raise ValueError(f"HTTP {error.response.status_code} for {address}") from None
    except httpx.HTTPError as error:
        raise ValueError(f"No download ({type(error).__name__}): {address}") from None
    return b"".join(parts)


def _client():
    return httpx.Client(timeout=60, transport=httpx.HTTPTransport(retries=2))


def _need_network(settings, what):
    if settings.mode == "only_local":
        raise ValueError(f"{what} needs a download, and the setting only_local allows no online access")


def _folder(root: Path):
    return root / ".runtime/free-sounds"


def _extension(path):
    return path.rsplit(".", 1)[-1].lower()


def _stem(path):
    """The path without the running number or letter at its end: recordings that share it are one set."""
    name = re.sub(r"(?<=\d)_s\d+$", "", path.rsplit(".", 1)[0])  # Impact 1_s06, Impact 2_s06
    return re.sub(r"[\s_\-(.]*(?:\d+|(?<=[\s_\-(.])[a-d])\)?$", "", name, flags=re.IGNORECASE) or name


def _natural(path):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", path.lower())]


def _build(client):
    def text(repository, commit, path):
        return _get(client, f"{RAW}{repository}/{commit}/{path}").decode("utf-8")

    with ThreadPoolExecutor(8) as pool:
        catalog = pool.submit(text, *SFX_LIBRARY, "CATALOG.csv")
        manifests = {repository: pool.submit(text, repository, commit, "MANIFEST.tsv")
                     for repository, commit in OPENGAMEART.items()}
        meta = json.loads(text(*META, META_PACK + "manifest.json"))
        # The index has one file per category, named after the capitals that open each file name.
        names = sorted({re.match(r"[A-Z]+(?![a-z])", x["file"]).group() for x in meta["samples"]})
        categories = [pool.submit(text, *META, f"{META_PACK}index/{name}.json") for name in names]
        sets, seen = {}, set()

        def add(library, base, path, sha256, seconds, size, license_, page):
            if _extension(path) not in FORMATS or sha256 in seen:
                return
            seen.add(sha256)
            entry = sets.setdefault((base, _stem(path).lower(), _extension(path)), {
                "library": library, "base": base, "license": license_, "credit": "", "page": page,
                "summary": "", "loop": None, "synthesized": path.startswith(SYNTHESIZED), "takes": []})
            entry["takes"].append({"path": path, "sha256": sha256, "seconds": seconds, "bytes": size})

        base = "/".join(SFX_LIBRARY) + "/"
        for row in csv.DictReader(catalog.result().splitlines()):
            add("free-sfx-library", base, row["path"], row["sha256"], float(row["duration_s"] or 0) or None, None,
                "Unlicense" if row["source"] == "plopsnd" else "CC0-1.0",
                f"https://github.com/{SFX_LIBRARY[0]}")
        for repository, job in manifests.items():
            for row in csv.DictReader(job.result().splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE):
                if "/" in row["path"]:
                    add("opengameart", f"{repository}/{OPENGAMEART[repository]}/", row["path"], row["sha256"], None,
                        int(row["bytes"]), "CC0-1.0", "https://opengameart.org/content/" + row["path"].split("/")[0])
        base = "/".join(META) + "/"
        for job in categories:
            part = json.loads(job.result())
            for sound in part["sounds"]:
                takes = [{"path": f"{META_PACK}ogg/{x['file'].rsplit('.', 1)[0]}.ogg", "sha256": None,
                          "seconds": x["duration_s"], "bytes": None} for x in sound["takes"]]
                sets[base, sound["id"], "ogg"] = {
                    "library": "meta-open-sound", "base": base, "license": part["license"],
                    "credit": part["attribution"], "page": f"https://github.com/{META[0]}/tree/{META[1]}/{META_PACK}",
                    "summary": " ".join([sound["summary"], *sound["keywords"]]),
                    "loop": sound["classification"]["loop"], "synthesized": False, "takes": takes}
    formats = {}
    for (base, stem, kind), entry in sets.items():
        # Also across sister folders such as steps/flac/stone and steps/ogg/stone.
        place = re.sub(rf"(?<=/)(?:{'|'.join(FORMATS)})(?=/)", "*", stem)
        formats.setdefault((base, place), {})[kind] = entry
    result = {}
    for (base, stem), kinds in formats.items():
        count = max(len(x["takes"]) for x in kinds.values())
        kind = min((k for k, x in kinds.items() if len(x["takes"]) == count), key=FORMATS.index)
        entry = kinds[kind]
        entry["takes"].sort(key=lambda x: _natural(x["path"]))
        # Neutral on purpose: a listener who sees the file name must not learn what to expect.
        result["f" + hashlib.sha256(f"{base}{stem}.{kind}".encode()).hexdigest()[:10]] = entry
    return result


def load_index(root: Path, settings):
    pins = repr((INDEX_VERSION, SFX_LIBRARY, sorted(OPENGAMEART.items()), META))
    path = _folder(root) / f"index-{hashlib.sha256(pins.encode()).hexdigest()[:12]}.json"
    if not path.is_file():
        _need_network(settings, "The list of free sounds")
        with _client() as client:
            write_json(path, _build(client))
    return read_json(path)


def _words(text):
    words = re.findall(r"[a-z]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", text).lower())
    return {x[:-1] if len(x) > 3 and x.endswith("s") and not x.endswith("ss") else x for x in words}


def _match(term, name, rest):
    """3 for a word of the file name, 2 elsewhere in the path or description, 1 for the start of a word."""
    best = 3
    for word in _words(term):
        best = min(best, 3 if word in name else 2 if word in rest else
                   1 if any(x.startswith(word) for x in name | rest) else 0)
    return best


def search(root: Path, settings, groups, without="", min_takes=1, limit=12, with_credit=False):
    wanted = [[x for x in group.split(",") if _words(x)] for group in groups]
    if not all(wanted):
        raise ValueError("Search with English words; separate alternatives with commas, for example step,footstep")
    excluded, found, hidden = _words(without.replace(",", " ")), [], 0
    for identity, entry in load_index(root, settings).items():
        first = entry["takes"][0]["path"]
        name = _words(first.rsplit("/", 1)[-1].rsplit(".", 1)[0])
        rest = _words(first.rsplit("/", 1)[0].removeprefix(META_PACK) + " " + entry["summary"])
        scores = [max(_match(term, name, rest) for term in group) for group in wanted]
        if not all(scores) or excluded & (name | rest) or len(entry["takes"]) < min_takes:
            continue
        if entry["credit"] and not with_credit:
            hidden += 1
            continue
        found.append(((entry["synthesized"], -sum(scores), -min(len(entry["takes"]), 6), first), identity, entry))
    found.sort(key=lambda x: x[0])
    results = []
    for _, identity, entry in found[:limit]:
        seconds = [x["seconds"] for x in entry["takes"] if x["seconds"]]
        sizes = [x["bytes"] for x in entry["takes"] if x["bytes"]]
        item = {"id": identity, "takes": len(entry["takes"]), "first": entry["takes"][0]["path"],
                "library": entry["library"], "license": entry["license"]}
        if seconds:
            item["seconds"] = [min(seconds), max(seconds)]
        if sizes:
            item["kilobytes"] = [min(sizes) // 1000, max(sizes) // 1000]
        if entry["summary"]:
            item["summary"] = entry["summary"][:160]
        if entry["credit"]:
            item["credit"] = entry["credit"]
        if entry["synthesized"]:
            item["note"] = "made by code, not recorded"
        results.append(item)
    report = {"sets_found": len(found), "results": results,
              "note": "Names mislead: fetch the candidates with free-get and have them heard before choosing"}
    if hidden:
        report["sets_needing_credit"] = f"{hidden} more need a credit line in the game; show them with --with-credit"
    return report


def _numbers(text, count):
    numbers = []
    for part in text.split(","):
        found = re.fullmatch(r"\s*(\d+)(?:-(\d+))?\s*", part)
        if not found:
            raise ValueError("Write takes as numbers and ranges, for example 1,3-5")
        first, last = int(found[1]), int(found[2] or found[1])
        if not 1 <= first <= last <= count:
            raise ValueError(f"This set has takes 1 to {count}")
        numbers += [x for x in range(first, last + 1) if x not in numbers]
    return numbers


def _entry(root, settings, identity):
    entry = load_index(root, settings).get(identity)
    if not entry:
        raise ValueError("No free sound has this ID; take it from free-search")
    return entry


def _fetch(root, settings, identity, entry, numbers):
    """Download the chosen recordings once; later calls read the saved copies and check them again."""
    def one(number):
        take = entry["takes"][number - 1]
        path = _folder(root) / "files" / f"{identity}-{number:02}.{_extension(take['path'])}"
        record = path.with_name(path.name + ".json")
        if path.is_file() and record.is_file():
            if digest(path) != read_json(record)["sha256"]:
                raise ValueError(f"The saved file changed; remove it and fetch it again: {path}")
            return path
        _need_network(settings, "This recording")
        address = RAW + entry["base"] + quote(take["path"])
        data = _get(client, address)
        actual = hashlib.sha256(data).hexdigest()
        if take["sha256"] and actual != take["sha256"]:
            raise ValueError(f"The downloaded file differs from the list of its collection: {address}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        write_json(record, {"url": address, "sha256": actual})
        return path

    with _client() as client, ThreadPoolExecutor(6) as pool:
        return list(pool.map(one, numbers))


def _db(value):
    return round(20 * float(np.log10(max(value, 1e-9))), 1)


def inspect(path: Path):
    """Where the sound lies in a WAV, how loud it is, and the faults that numbers can show."""
    data, rate = sf.read(path, dtype="float32", always_2d=True)
    level = np.abs(data).max(axis=1)
    peak = float(level.max()) if len(level) else 0
    if peak < 1e-4:
        raise ValueError(f"The recording is silent: {path.name}")
    heard = np.flatnonzero(level > peak * 10 ** (-45 / 20))
    window = min(len(data), rate // 10)
    energy = np.cumsum(np.concatenate(([0], (data.astype(np.float64) ** 2).mean(axis=1))))
    loudest = float(np.sqrt(((energy[window:] - energy[:-window]) / window).max()))
    attack = float(np.flatnonzero(level > peak * 0.1)[0] / rate)
    # A new event starts when the level passes 6% of the peak after a quarter of a second below it.
    frame, events, quiet = rate // 50, [], 99
    for index in range(0, len(level), frame):
        if level[index:index + frame].max() > peak * 0.06:
            if quiet > 12:
                events.append(round(index / rate, 2))
            quiet = 0
        else:
            quiet += 1
    notes = []
    if peak > 0.98 and np.count_nonzero(level > peak * 0.999) > 20:
        notes.append("clipped")
    if attack > 0.05:
        notes.append(f"takes {attack:.2f} s to get going: silence, noise or a slow start")
    edge, loud = max(1, rate // 100), peak * 10 ** (-30 / 20)
    if level[-edge:].max() > loud:
        notes.append("sounding at both ends: a loop or a cut piece" if len(data) > 2 * rate and level[:edge].max() > loud
                     else "still sounding when the file ends")
    if 1 < len(events):
        notes.append(f"{len(events)} separate events")
    return {"seconds": round(len(data) / rate, 3), "channels": data.shape[1], "peak_dbfs": round(20 * float(np.log10(peak)), 2),
            "loudest_tenth_dbfs": _db(loudest), "sound_from": round(float(heard[0]) / rate, 4),
            "sound_to": round(float(heard[-1] + 1) / rate, 4), "events_at": events[:20], "notes": notes}


def get(root: Path, settings, identity, takes="", output: Path | None = None, ffmpeg=None):
    entry = _entry(root, settings, identity)
    count = len(entry["takes"])
    numbers = _numbers(takes or f"1-{min(count, 8)}", count)
    files = _fetch(root, settings, identity, entry, numbers)
    if output:
        output.mkdir(parents=True, exist_ok=True)
    reports = []
    with tempfile.TemporaryDirectory() as temporary:
        for number, path in zip(numbers, files, strict=True):
            plain = Path(temporary) / f"{identity}-{number:02}.wav"
            decode(path, plain, ffmpeg=ffmpeg)
            report = {"take": number, "file": str(path), "from": entry["takes"][number - 1]["path"], **inspect(plain)}
            if output:
                copy = output / plain.name
                data, rate = sf.read(plain, dtype="float32", always_2d=True)
                sf.write(copy, data * (10 ** (-3 / 20) / np.abs(data).max()), rate, subtype="PCM_16")
                report["listening_copy"] = str(copy)
            reports.append(report)
    return {"id": identity, "library": entry["library"], "license": entry["license"], "credit": entry["credit"],
            "page": entry["page"], "takes_in_set": count, "takes": reports,
            "note": "Measured, not heard. Listening copies are raised to the same peak, the files are untouched"}


def bring_in(root: Path, settings, identity, name, kind="sfx", takes="", trim=False, peak_db=None,
             channels="preserve", max_voices=None, cooldown_ms=None):
    """Import chosen takes with their origin; on request cut the silence and give the whole set one gain."""
    from .jobs import submit
    entry = _entry(root, settings, identity)
    numbers = _numbers(takes or "1", len(entry["takes"]))
    names = [name if len(numbers) == 1 else f"{name}_{x:02}" for x in range(1, len(numbers) + 1)]
    edited = trim or peak_db is not None
    # Before an edit the decoded sound stays as it is. Lowering loud files one by one would change the set's balance.
    export = Export(subtype="FLOAT") if edited else Export(channels=channels)
    # Requests first: a bad name is reported before any download.
    requests = []
    for asset, number in zip(names, numbers, strict=True):
        take = entry["takes"][number - 1]
        requests.append(ImportRequest(
            name=asset, kind=kind, source="pending", provider="free_sound", model=entry["library"],
            notes=f"Free sound {identity}, take {number}: {take['path']}", export=export,
            playback={"intent": "loop" if entry["loop"] else "once", "max_voices": max_voices,
                      "cooldown_ms": cooldown_ms},
            origin=Origin(url=RAW + entry["base"] + quote(take["path"]), page=entry["page"],
                          license=entry["license"], credit=entry["credit"])))
    files = _fetch(root, settings, identity, entry, numbers)
    done = []

    def note(item, job):
        item["jobs"].append(job["id"])
        item["warnings"] += job.get("warnings", [])
        item.update(status=job["status"], revision=job["revision"],
                    master=str(Path(job["revision"]) / "take-001/master.wav"))
        if job.get("error"):
            item["error"] = job["error"]

    for request, path in zip(requests, files, strict=True):
        done.append({"name": request.name, "jobs": [], "warnings": []})
        note(done[-1], submit(root, "import", request.model_copy(
            update={"source": str(path), "source_sha256": digest(path)})))
    if edited and all(x["status"] == "completed" for x in done):
        facts = []
        with tempfile.TemporaryDirectory() as temporary:
            for item in done:
                mixed = Path(temporary) / "mixed.wav"
                decode(Path(item["master"]), mixed, channels=channels, ffmpeg=settings.ffmpeg)
                facts.append(inspect(mixed))
        loudest = max(x["peak_dbfs"] for x in facts)
        gain = min(0, -0.1 - loudest) if peak_db is None else max(-96, min(48, peak_db - loudest))
        for item, fact in zip(done, facts, strict=True):
            start = max(0, fact["sound_from"] - 0.005) if trim else 0
            end = fact["sound_to"] + 0.02
            length = min(end, fact["seconds"]) - start
            note(item, submit(root, "edit", EditRequest(
                name=item["name"], source=item["master"], start_seconds=start,
                end_seconds=end if trim and end < fact["seconds"] - 0.001 else None, gain_db=gain,
                # The start is cut in silence and keeps its full attack; the end gets a fade against a click.
                fade_out_seconds=min(0.01, length / 4) if trim else 0, export=Export(channels=channels),
                notes="Silence cut" if trim else "One gain for the whole set")))
    return {"status": "completed" if all(x["status"] == "completed" for x in done) else "failed",
            "sounds": done, "license": entry["license"], "credit": entry["credit"],
            "note": "Imported, not heard. Have the delivered files heard like any other sound"}
