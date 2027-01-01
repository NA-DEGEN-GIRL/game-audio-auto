# Runtime and requests

The runtime root is four parents above this skill's `scripts/audioctl.py` after resolving its junction/symlink. Run that wrapper with an available Python, or run the following from the runtime root:

The wrapper supports `--execution local|windows|auto`, `runtime-status` and `runtime-configure`. Read [execution-setup.md](execution-setup.md) for OS-specific preparation, registration and stable job routing; read [windows-bridge.md](windows-bridge.md) for cross-host file transfer. Runtime commands below are unchanged.

```sh
uv sync --locked --python 3.12
uv run --no-sync python -m game_audio.cli doctor
uv run --no-sync python -m game_audio.cli --root /absolute/runtime plan /absolute/request.json
```

Install FFmpeg on PATH (or set `ffmpeg` in `audio-system.local.json`). Use `--root` **before** the subcommand; JSON paths and relative audio paths resolve against that root. For another game project, keep this shared runtime and pass absolute source/output paths. Do not synchronize the 3D project's environment.

`src/game_audio/models.py` owns validation and `src/game_audio/cli.py --help`/CLI `--help` owns commands. JSON rejects unknown fields. The settings file is validated by `Settings`; edit the relevant field without replacing other configuration. `doctor` describes local key state, not connector capabilities or listening quality.

## Core operations

| Command after `python -m game_audio.cli` | Effect |
| --- | --- |
| `doctor [--online]` | Local prerequisites; optional read-only account query |
| `mode auto` / `mode only_local` | Allow remote generation, or block all of it; read-only queries such as `account` still run |
| `key-status requested` / `declined` / `configured` | Record key setup state without handling a secret |
| `plan request.json` | Validate generation and show provider, count, estimate and blockers; no submission |
| `generate request.json --async` | Start the specified takes and return a job ID |
| `import import.json` | Snapshot existing supplied, plugin or Hub audio, export locally and record provenance |
| `free-search WORDS… [--without W] [--min-takes N] [--limit N] [--with-credit]` | Find [free recordings](free-sounds.md) by name. Commas separate alternatives, every argument must match |
| `free-get ID [--takes 1,3-5] [--output DIR]` | Download and measure recordings of one set, on request with neutral listening copies; does not listen |
| `free-import ID --name NAME [--takes 1,3-5] [--kind sfx\|ambience] [--trim] [--peak-db DB] [--channels mono] [--max-voices N] [--cooldown-ms MS]` | Import chosen recordings with their origin; several become `NAME_01`, `NAME_02`, … |
| `edit edit.json [--async]` | Create a revision with trim/gain/fades/loop processing |
| `finish-dialogue finish.json [--async]` | Create a local density-finished child revision while preserving the source |
| `job JOB_ID` | Inspect progress, outputs or failure |
| `resume JOB_ID [--async]` | Continue the saved job without replacing its provider/request |
| `account`, `voices [--page-token TOKEN]`, `history [--start-after ID]` | Read-only ElevenLabs queries |
| `library-voices [--locale ko-KR] [--gender G] [--age A] [--use-case U] [--search TEXT] [--sort S] [--min-notice-days N] [--custom-rates] [--page N]` | Find [native speakers](elevenlabs-voices.md#find-a-voice-in-the-library) in the public ElevenLabs library; read-only |
| `voice-plan design.json`, `voice-create design.json`, `voice-show NAME` | Design or remix a character voice, or inspect its saved record. `provider` is required: `elevenlabs` makes [three previews](elevenlabs-voices.md#design-a-voice), `gemini` creates [one voice](gemini-voices.md#design-once-direct-each-line) |
| `voice-keep NAME --preview N [--as NEW_NAME]` | Store the chosen ElevenLabs preview as a permanent voice; uses one voice slot of the account. `--as` stores another preview of the same design under its own name |
| `voice-decide NAME --status trial\|accepted\|rejected --by user\|agent --reason TEXT` | [Record who chose](elevenlabs-voices.md#record-the-choice) or refused a stored voice; local only, earlier decisions are kept |
| `gemini-voices [--page-token TOKEN]`, `gemini-voice ID`, `gemini-model [MODEL]` | Read-only Gemini voice/model queries; no audio generation. `gemini-voice` also saves the current expiry of a local character |
| `recover-history JOB_ID --take 1 --history-id ID` | Recover an identified previous result, zero POSTs; then resume |
| `analyze master.wav` | Numerical WAV/PCM inspection, no listening |
| `audition a.wav b.wav --output preview.wav --repeat 3 --target-lufs -18` | Level-matched preview with A/B labels in adjacent JSON |
| `review REVISION --take 1 --spec review.json` | Save actual evidence bound to an audio hash |
| `verify REVISION` | Check source/request/export integrity |

`generate` without `--async` waits. Prefer async for generation; poll `job` and report meaningful progress. Windows workers start hidden. Job status `completed` means files exported; quality remains in separate review sidecars. A failed partial revision has no completed manifest. A lost worker is reported as interrupted; resume its ID. Do not start a second submission while the first is still running.

## Default route per kind

With `provider: "auto"`, speech resolves to ElevenLabs `eleven_v4`. Music with `instrumental: false` resolves to ElevenLabs. Effects, ambience and instrumental music resolve to `hub_soundgen` with transport `skill`: `plan` names the route, `generate` refuses with that message, and nothing is submitted. Make the sound with the `hub-soundgen` skill and [import](#import-and-local-editing) its WAV. The runtime itself generates only with `elevenlabs` and `gemini`; except for speech, a `model` needs its `provider`. It has no local generator: `only_local` blocks every generation here and leaves import, editing and review. [Local speech](local-voices.md) comes from `comfy-bridge`, outside this runtime, and is imported like a Hub file. Saved jobs keep their recorded selection, and finished files from the removed local models stay readable and editable.

## Generation example: a named provider

```json
{
  "name": "wood_door_close",
  "kind": "sfx",
  "prompt": "One heavy wooden door closing, a short hinge creak into a solid low wooden impact and a small metal latch click. Close perspective, restrained room reflection, isolated event with complete decay, no voices or music.",
  "provider": "elevenlabs",
  "duration_seconds": 2,
  "variants": 1,
  "purpose": "nearby interior door interaction",
  "acceptance": ["one readable close event", "no cut-off decay", "fits a small wooden room"],
  "playback": {"intent": "once", "spatial": "3d", "avoid_immediate_repeat": true},
  "export": {"sample_rate": 48000, "channels": "mono", "subtype": "PCM_24"}
}
```

Common generation fields: `name`, `kind` (`sfx|ambience|dialogue|music`), `prompt`, `provider`, optional `model`, `duration_seconds`, `variants` (default 1), `seed`, `purpose`, `acceptance`, `playback`, `export`, optional `max_credits`, and `max_retries` (default 2, range 0–5, per take). See [retry behavior](retries.md); the cap survives resume, and no retry is sent that could pass `max_credits`. Non-dialogue needs duration. ElevenLabs SFX takes 0.5–30 s; native looping is a request, still requiring listening review.

Dialogue uses exact spoken `prompt`, `language`, and `voice_id` for ElevenLabs. Omit duration; speech controls actual length. Put musical tempo and key in the prompt; the `bpm`/`key` fields are rejected for ElevenLabs. Seeds are best-effort controls only where sent, not a guarantee of cross-provider reproducibility.

[elevenlabs-voices.md](elevenlabs-voices.md) holds the voice and dialogue requests for the default route, including `[tags]`, `stability` and `similarity`. `provider: "gemini"` uses a separate key, a persistent `voice_id` and a short acting `instruction`; see [gemini-voices.md](gemini-voices.md). `dialogue_processing` accepts `auto` (default), `none` or `density`. Auto selects density only for Gemini dialogue; other providers remain unprocessed. Set `none` for an untouched delivery or `density` for an explicitly requested density finish on another dialogue provider. The generation's original `revision` remains preserved; use the job's `delivery_revisions` for finished deliveries and `finishing_jobs` for their local processing jobs. Do not mistake the preserved generation revision for the selected finished delivery.

## Dialogue routing

With `provider: "auto"`, every `dialogue_role` selects `eleven_v4`. A missing ElevenLabs key is a blocker, not a provider fallback. Set `dialogue_role` to `character` or `narration` to record the intended use. A request with a `gemini-…` model, or without a model but with a stored Gemini voice (`voice_…`), goes to Gemini, so an existing character does not change its voice. An ID that fits neither provider is refused until `provider` is written, and so is a voice of one provider with the other.

Explicit provider and established character choices take precedence. Write their provider, model and voice together. Set `model` to `eleven_v4_turbo` for low latency or `eleven_v3` for a character accepted on it. Saved jobs keep their recorded selection and are never re-routed. The same guarded endpoint and private key apply to all ElevenLabs speech; see [the models](providers.md#speech-models).

## ElevenLabs BGM v2.5

Use this route when ElevenLabs music is chosen. Save a request such as `.work/bgm-v2_5.json`, adapting the musical brief and duration to the actual task:

```json
{
  "name": "boss_bgm_v2_5",
  "kind": "music",
  "provider": "elevenlabs",
  "model": "music_v2_5",
  "prompt": "Instrumental dark fantasy boss battle. Menacing low strings, dissonant pipe organ, metallic percussion and a distorted music-box motif. Relentless tension at 156 BPM in D minor, grotesque and threatening, no cheerful carnival melody. Leave space for combat sound effects.",
  "duration_seconds": 32,
  "variants": 1,
  "instrumental": true,
  "purpose": "boss battle",
  "acceptance": ["threatening rather than cheerful", "no vocals", "space for combat cues"],
  "playback": {"intent": "loop", "spatial": "2d"},
  "export": {"sample_rate": 48000, "channels": "preserve", "subtype": "PCM_24"}
}
```

```sh
uv run --no-sync python -m game_audio.cli plan .work/bgm-v2_5.json
uv run --no-sync python -m game_audio.cli generate .work/bgm-v2_5.json --async
uv run --no-sync python -m game_audio.cli job JOB_ID
```

`plan` must resolve to `elevenlabs`, `music_v2_5`, transport `api` before submission. Existing key resolution applies. The `music_eligibility` entry of the plan is an optional note and blocks nothing. A music credit cap that the runtime cannot estimate is a reported blocker. Planning submits nothing; run generation only for the requested takes. The receipt records the model, prompt, returned IDs and original format. Instrumental defaults to true; loop intent still needs musical loop editing/review. Prompt-mode music does not send the local request's seed. Explicit `music_v2` requests remain available for an intentional older-version comparison, and `music_v1` until ElevenLabs removes it on 2027-01-31; no automatic downgrade occurs.

## Song with lyrics

```json
{
  "name": "tavern_song",
  "kind": "music",
  "instrumental": false,
  "prompt": "Warm medieval tavern folk song, 96 BPM, lute, fiddle and hand drum, friendly middle-aged male lead with a small group joining the chorus, sung in Korean. Lyrics begin at 5 seconds.\n[Verse]\n등불 아래 모여 앉아\n지친 신발 벗어 두고\n[Chorus]\n잔을 들어라, 밤은 길다\n내일 일은 내일 하자",
  "duration_seconds": 40,
  "purpose": "tavern background song",
  "acceptance": ["all lyric lines are sung", "words are clear in Korean", "no extra verses"],
  "playback": {"intent": "once", "spatial": "2d"}
}
```

`plan` must show `elevenlabs`, `music_v2_5`. Everything else follows the BGM route above. See [songs with lyrics](music.md#songs-with-lyrics) for writing and checking them.

## Import and local editing

A finished `hub-soundgen` file:

```json
{
  "name": "slash_wind_01", "kind": "sfx", "source": "/absolute/hub/output.wav",
  "provider": "openai_sound", "model": "unknown", "transport": "hub",
  "request_id": "returned-nonce", "prompt": "the actual submitted description",
  "playback": {"intent": "once", "spatial": "3d"}
}
```

`source` is the verified `wavPath`, on the computer that ran the Hub. For OpenAI Sound used natively in a ChatGPT session set `transport: "plugin"` and its task ID. An ElevenLabs plugin file uses `provider: "elevenlabs"`, its model and `transport: "plugin"`. A local line uses `provider: "comfy_bridge"` and `transport: "local"`; see [the example](local-voices.md#into-the-library).

A recording somebody else made, found outside `free-import`, carries its origin. `license` and `url` are required, and `credit` as well for CC BY:

```json
{
  "name": "bell_tower", "kind": "sfx", "source": "/absolute/downloads/bell.wav",
  "origin": {"url": "https://example.org/bell.wav", "page": "https://example.org/bell",
             "license": "CC BY 4.0", "credit": "“Bell” by A. Recordist, CC BY 4.0"}
}
```

The manifest keeps `origin`, and edited versions inherit it. `free-import` fills it in by itself.

Use actual metadata or `unknown`; do not invent IDs. `source_sha256` can bind the intended source. Import never uploads or regenerates audio. It preserves the raw input, then exports a WAV and its OGG copy. Audio that is above full scale after conversion, which a mix from stereo to mono alone can cause, is lowered by one constant gain to a peak of -0.1 dBFS; the job's `warnings` and `headroom_gain_db` in the analysis say by how much, and the untouched source stays in the revision. Distortion already in the source remains. `export.subtype: "FLOAT"` keeps the original level. `edit` still refuses a gain that would clip.

```json
{
  "name": "forest_loop", "source": "/absolute/revision/take-001/master.wav",
  "start_seconds": 0.25, "end_seconds": 20.25, "gain_db": -2,
  "loop_crossfade_seconds": 0.15,
  "export": {"sample_rate": 48000, "channels": "preserve", "subtype": "PCM_24"}
}
```

Optional edit fields: `source_sha256`, `parent_revision`, `fade_in_seconds`, `fade_out_seconds`, `notes`, `playback`. The parent is inferred only from an actual matching manifest take. If supplied, `parent_revision` must match it. Omitting playback preserves the parent settings. Timing edits clear an inherited sync anchor for rechecking; a crossfade implies loop intent unless playback was explicitly supplied.

Loop crossfade rotates the start past the overlap and shortens the result by that overlap duration. It measures how alike the two ends are and keeps the level even, for rain as well as for a steady hum. It is useful for steady ambience; it does not find musical beats or promise seamless rhythm. Other authoring (layer mixing, custom EQ, denoising, precise beat editing) can use trusted local tools/FFmpeg with explicit source files, recorded operations and a new imported result. Those are not implicit CLI flags.

## Dialogue density finishing

`finish-dialogue` processes an existing take locally without another provider call:

```json
{
  "name": "mage_warning_density",
  "source": "/absolute/revision/take-001/master.wav",
  "preset": "density",
  "low_shelf_db": -2,
  "presence_db": 1.5,
  "export": {"sample_rate": 48000, "channels": "mono", "subtype": "PCM_24"}
}
```

```sh
uv run --no-sync python -m game_audio.cli finish-dialogue .work/finish.json
```

The density preset uses gentle EQ and adaptive 2:1 RMS compression. `low_shelf_db` accepts -6 to 0 dB; `presence_db` accepts 0 to 4.5 dB. It preserves timing/pitch, records processing settings and binds a child to the matching source manifest. Optional `source_sha256`, `parent_revision`, `playback` and `notes` follow the same provenance principles as edits. Use the original performance for alternate finishes rather than repeatedly processing a finished copy. It applies only the negative gain needed for -1.2 dBTP headroom; this is not an in-game loudness target or listening approval. Small-phoneme/detail enhancement is not a named runtime preset; author it separately when requested and retain its exact recipe.

## Evidence and artifacts

`.assets/jobs/ID.json` stores durable job state. `.assets/audio/NAME/REVISION/` holds the source snapshot/request, provider raw audio and receipts, takes as `master.wav` with a `master.ogg` copy ([which to use](review-integration.md#wav-or-ogg)), analysis, review and final `manifest.json`. `.work/` holds disposable-to-the-workflow previews/comparisons, but do not blanket-delete it. Keep `.secrets/`, `.runtime/` and settings private.

Review example fields are `audio_sha256`, `listening`, `method`, `listened_ranges_seconds`, `repetition`, `integration`, `evidence`, `findings`, `untested`. Pass/fail listening decisions require the actual method and listened ranges within the file. Repetition/integration decisions require evidence. A review cannot attach to a different audio hash. Review changes are archived separately and do not change source audio. Never enter a passing value to satisfy the schema if the listening/playback did not happen.

Default delivery is the intended takes, raw source where useful and manifest/playback notes. Request-specific copies to a game's asset folder should retain provenance; verify target import/playback only when that integration is in scope.
