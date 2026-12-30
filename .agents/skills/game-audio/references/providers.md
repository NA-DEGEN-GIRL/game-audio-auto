# ElevenLabs access and plugin cooperation

ElevenLabs makes speech and songs with lyrics by default, and any other sound when the user names it or leaves the choice to you; [SKILL.md](../SKILL.md#choose-the-tool) owns that decision. How to choose, design and direct a voice is in [elevenlabs-voices.md](elevenlabs-voices.md). Gemini speech has separate credentials, voices and APIs: [gemini-voices.md](gemini-voices.md).

## Access check

Use the current tool inventory or tool search to discover actual ElevenLabs capabilities. Check that the tool supports this kind of audio, returns a playable/local output or downloadable asset, and exposes enough result identity to recover it. A connection UI or installed skill is not an authenticated generation test. Prefer a read-only account/voice query when available; do not spend credits just to test authentication.

The ElevenLabs plugin installed when this skill was authored contains provider skills for `sound-effects`, `text-to-speech`, `music` and `setup-api-key`. Their generation examples use the official SDK/API and `ELEVENLABS_API_KEY`. Installation of these instructions does not remove the key requirement. If a future connector supplies working managed authentication, use it without requesting a redundant local key. Do not extract connector secrets or modify the plugin cache.

Use the installed relevant skill for prompting and supported SDK operations; reconcile stale model/parameter examples against current official API documentation. Keep this game skill's model selection, routing, requested take count, provenance and review workflow around the provider operation. The runtime's guarded API adapter supports standard SFX/TTS/music and is the direct route when the plugin lacks the selected model; advanced plugin operations can be imported as existing files.

## Speech models

| Model | Use |
| --- | --- |
| `eleven_v4` | Default for all speech since 2026-12-29 |
| `eleven_v4_turbo` | Low latency or half the cost, when the user asks for it or for drafts |
| `eleven_v3` | Only by name, or for a character accepted on it |
| `eleven_ttv_v4` | Designs and remixes voices; the runtime names it because the service still defaults to v3 for remixes |

An accepted character keeps its model, and saved jobs are never rewritten by a change of default. Voices designed for v4 also work with older models. Clones made for older models can sound different on v4 or need retraining with the speaker's consent; do not create or retrain a clone when an existing or designed voice suffices. The recording matters more for a clone than for a design, because a clone takes over its tone. ElevenLabs [asks for](https://elevenlabs.io/docs/eleven-creative/voices/voice-cloning/instant-voice-cloning) one to two clean minutes in one consistent tone; use calm speech for a character who mostly talks. In a test with two of our voices on 2026-12-30 a shouted sample made ordinary lines sound shouted, and a sample mixing calm, shouted and tearful speech improved shouts and tears but made ordinary lines tenser.

The runtime calls `POST /v1/text-to-speech/{voice_id}` with the exact text and tags, `model_id`, `language_code`, `stability` and `similarity` if given and a best-effort seed; the same seed does not guarantee identical audio. It makes one file with one speaker per take. Its limit is 5,000 characters per request, although v4 accepts 100,000. v4 also has `clone_strength` for professional clones, which the runtime does not send.

When a performance is wrong, look at voice, wording and direction separately, and change one of them per comparison. Compare directions in two languages only with the same voice, words, model and finishing, and with several takes each; one take per condition cannot separate the effect from chance. Test in the language of the game. Label comparisons between tools as different voices, not as one speaker on two models.

The connected ElevenLabs plugin lists `eleven_v4` too. Use it when no private key is set, if it supports the needed settings and saving; with a key the runtime comes first, because it records requests and can resume them. Do not modify the plugin cache.

## Music v2.5 model and transport

For ElevenLabs music, select Music v2.5 unless the user names an older version. The official REST model ID is **`music_v2_5`**. The runtime selects it when the request names `elevenlabs` or asks for vocals; write the model explicitly for clear provenance. Do not rely on the server's omitted-model default: that is still `music_v1`, which ElevenLabs removes on 2027-01-31.

The connected plugin inventory checked 2026-09-15 exposed only `eleven_music_v1` and `eleven_music_v2`. Those are plugin IDs, not the REST IDs. Use the guarded CLI/API route with the existing private key while that limitation holds. Do not invent an `eleven_music_v2_5` plugin enum, modify the plugin cache, or use v2 as a substitute. A future plugin can be used after its actual schema and result metadata support the selected version. Missing v2.5 access or a rejected request is not permission to switch models or submit another paid take.

The runtime calls `POST https://api.elevenlabs.io/v1/music` with `model_id: "music_v2_5"`, the submitted `prompt` (at most 4100 characters), `music_length_ms` (3000–600000) and `force_instrumental` (true for instrumental BGM, false for [songs with lyrics](music.md#songs-with-lyrics)). It uses `output_format=auto` (48 kHz MP3 at 192 kbps for the v2 models) and omits seed: this endpoint does not allow seed with a prompt. BPM/key direction belongs in the prompt. Use [the complete runtime request](runtime.md#elevenlabs-bgm-v25), then `plan`, `generate --async`, and the returned job ID; do not create an untracked one-off HTTP script.

Preserve the actual requested model in `remote.json` and the manifest, with any returned song/request ID. Retain the observed model of imported older audio; a new default does not turn a v2 take into v2.5. Model capability and [actual-use eligibility](music.md#eleven-music-eligibility) are separate checks.

## Private key handling

The CLI checks, in order:

1. Process `ELEVENLABS_API_KEY`, then `ELEVEN_API_KEY`.
2. `ELEVENLABS_API_KEY_FILE` if set; otherwise the configured `elevenlabs_key_file`, default `.secrets/elevenlabs_api_key` under the runtime root.

The private file contains the key alone. `doctor` reports only presence/source, not the value. `doctor --online` reads subscription/credit availability. `.secrets/`, `.env*`, settings, logs and generated files are excluded from Git. Never place a key in a request JSON, URL, command argument or transcript. Do not scan unrelated credential files.

If the user already chose a private path, use it; do not force the plugin's example `.env` convention or ask to rotate a valid key. If using an official SDK example directly, supply the key only inside that process. No global environment change is needed.

`key-status requested` records a question already asked; it does not ask the question itself. `key-status declined` records that the user wants no ElevenLabs key: do not ask again. It leaves the other tools available; `mode only_local` is the separate choice to block all remote generation. `key-status configured` records setup state, while a real read query is the authentication evidence. Key presence never changes the default tool: speech, a song or a request that names ElevenLabs reports a blocker without its key, and Gemini speech does so without the Gemini key. The runtime cannot inspect connector-managed authentication. Existing audio import/edit stays local regardless of its original provider.

An invalid/unauthorized key is not a successful capability check. Explain the observed failure once; editing existing audio can continue. If the user explicitly required ElevenLabs, do not relabel another tool's result as fulfilling that requirement. Do not silently reroute an already submitted job.

## Paid calls and recovery

A request to make a sound covers its requested standard takes. Do not add another credit-confirmation step within that scope. Resolve an actually missing budget or new unrequested spending before doing it. Creating this skill or a benchmark plan is not itself a request to generate paid test sounds.

The adapter saves each attempt in `remote.json` and records returned request/history/song IDs. Explicit transient HTTP failures are retried up to two times by default with backoff; lost responses are reconciled first. See [retries and recovery](retries.md) for statuses, limits and resume behavior. It reads subscription balance before each new take or resumed generation. SFX cost is estimated locally at the documented 40 credits/second and TTS conservatively at one credit/character; these are planning estimates, not server limits. The receipt keeps the billed `character-cost`: one 1-second v3 request on 2026-12-28 was billed 11. The retry-inclusive estimate must fit `max_credits`. Current music pricing is not estimated by the adapter, so a music request with `max_credits` blocks until that budget is resolved.

After a timeout/crash, query the saved job and receipt. `resume` reuses downloaded source audio and completed takes; it retries recorded transient HTTP failures within the saved limit but does not repeat uncertain paid attempts. Use `history` to identify the original result. `recover-history` requires a captured matching history/request ID plus matching text/model (and voice for TTS). If no ID was captured or music needs provider-specific recovery, inspect the provider's existing result and import the verified file. Do not substitute another item with the same prompt or create a replacement automatically.

For plugin calls, preserve a pending receipt before submission (prompt/model, requested count, timestamp, tool name; no secrets), then save returned IDs/file locations. On ambiguous completion, reconcile that same operation through available history/job tools. Do not invoke the CLI as a second generation attempt. A raw file can be preserved through `import` with `transport: "plugin"` and the observed request ID.

## Format and API scope

Effects and ambience use **`eleven_text_to_sound_v3`** (0.5–30 seconds). It follows prompts with several parts in order, so list events as they should happen; exact repeat counts are not reliable. v3 accepts `loop: true` (a real request on 2026-12-28), although one vendor blog post still limits looping to v2, so listen to the seam. `eleven_text_to_sound_v2` remains the server's omitted-model default but is removed on **2027-03-01**; the runtime accepts it only for older work and says so in the plan.

ElevenLabs SFX descriptions are limited to **450 characters**. Count the actual submitted string before a paid call; keep action, material, perspective and necessary exclusions. The plugin's model schema and cost estimate may omit this constraint and accept an overlong node, while the generation later fails validation. [Official SFX guide](https://elevenlabs.io/docs/eleven-creative/playground/sound-effects).

The core adapter supports standard text SFX, existing-voice TTS, prompt-based music, and [designing and remixing voices](elevenlabs-voices.md#design-a-voice). Voice cloning, multi-speaker dialogue, alignment, isolation, stems, music composition-plan editing and inpainting use a relevant available plugin/SDK operation when requested; they are not implemented CLI flags.

The API also returns WAV up to 48 kHz for SFX and TTS (44.1 kHz and above needs the Pro tier); the adapter does not request it. For SFX/TTS the initial core adapter saves MP3 (`mp3_44100_128` compatibility default; configure a permitted higher bitrate such as `mp3_44100_192` after checking the plan). Music requests use the API's `auto` MP3 format. The original is retained alongside the decoded WAV. For a required lossless provider source, select an available plugin/SDK lossless output path and import the correctly decoded file; do not call MP3-to-WAV lossless source generation.

Sources checked 2026-12-28: [models and removal dates](https://elevenlabs.io/docs/overview/models), [changelog](https://elevenlabs.io/docs/changelog), [SFX API](https://elevenlabs.io/docs/api-reference/text-to-sound-effects/convert), [TTS API](https://elevenlabs.io/docs/api-reference/text-to-speech/convert), [Music API](https://elevenlabs.io/docs/api-reference/music/compose), [Authentication](https://elevenlabs.io/docs/api-reference/authentication).
