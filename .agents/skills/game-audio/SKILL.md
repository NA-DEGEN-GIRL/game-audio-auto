---
name: game-audio
description: Create, edit and review game audio such as effects, ambience, background music, songs with lyrics, character voices, variations, loops and animation cues, or explain the options. Defaults are hub-soundgen for effects, ambience and instrumental music, ElevenLabs Music for songs and Gemini for voices. The user can name ElevenLabs for any of them, or leave the choice to the agent. Accepted voices are kept.
---

# Game Audio

Create sounds that work in the requested game: recognizable actions/materials, useful timing, consistent space and character, and convincing repeated playback. A successful model call alone does not establish those qualities.

## Quick help

For `$game-audio 설명서`, usage/help, or a reminder of available options, read [quick manual](references/quick-manual.ko.md) and give a short Korean guide with the defaults, relevant options and a few request examples. Help alone does not authorize generation, key inspection, network calls or installation. If the same request also asks for actual work, answer the relevant help and continue that authorized work.

## Start with the actual use

Inspect supplied assets and the relevant game/project context. Establish the event, material/action, sonic style, listening distance, duration or timing window, repetition pattern and delivery target. Infer routine choices; ask only about choices that materially change the result. Preserve explicit provider, voice, budget and local-only preferences.

Use one coherent sound brief across a related set. Short action cues usually need a clear onset and a complete decay. Choose dry or spatial recording according to the target game's mixing/reverb, not a universal rule. Do not force an engine or build a viewer for a file request.

## Choose the tool

| Sound | Default | Also available |
| --- | --- | --- |
| Effects, Foley, UI, impacts, creatures, wordless cries | `hub-soundgen` | ElevenLabs Sound Effects v3 |
| Ambience | `hub-soundgen` | ElevenLabs Sound Effects v3 with loop intent |
| Instrumental background music | `hub-soundgen` | ElevenLabs Music v2.5 |
| Songs with sung lyrics | ElevenLabs Music v2.5 | None: `hub-soundgen` does not sing |
| Any spoken words: characters, NPCs, bosses, narration | Gemini 3.8 Flash TTS with density finishing (밀도 강화) | ElevenLabs Eleven v3, or v4 by name |

How the user put it decides how far you may choose:

| The user | What to do |
| --- | --- |
| Names a tool, model or voice | It is binding for the sounds it was said about and only those: “ElevenLabs로 배경음” leaves the effects on their default. If it cannot make them, say so; do not replace it. |
| Says nothing about tools | Use the default at once, without asking. If it cannot make the sound, say why and name the tool that can; do not switch on your own. |
| Leaves it to you (“알아서 해줘”, “네가 골라”) | [Choose yourself](#when-the-choice-is-yours), sound by sound, from both columns. The default has no priority, nothing has to fail first, and you need not ask. Say in one line what you used and why. |
| Wants local models only | None is offered. Say so and do not install one. Importing and editing existing audio still works; `only_local` blocks every remote route, `hub-soundgen` and plugins included. |
| Has already accepted a voice or sound | Keep its provider, model and voice, whatever the current default is. |

A refusal, a blocked prompt or an unknown outcome is never a reason to send the same sound to another tool. Split a mixed request, such as a boss with a line, a hit and music, by the table and keep one brief across the parts.

### When the choice is yours

Pick what suits each sound. There is no measured quality ranking between these tools, so do not claim one.

- **Company:** a sound that joins an existing set, theme or character usually belongs with the tool that made the others.
- **Length and shape:** `hub-soundgen` makes up to 180 seconds and can place events in timed sections. ElevenLabs effects run 0.5–30 seconds from at most 450 characters and can be requested as a loop. ElevenLabs Music runs 3–600 seconds.
- **Feedback:** what the user liked or rejected for this kind of sound counts more than a general preference.
- **Cost:** `hub-soundgen` uses the connected OpenAI login's allowance, ElevenLabs its own credits. When both fit equally well, save the credits.

A finished take that misses the brief may be remade once with the other tool. Keep to the requested number of delivered sounds, and add no subscription or unrequested variants.

### Effects, ambience and instrumental music: hub-soundgen

The `hub-soundgen` skill owns the route, inputs, limits and recovery; follow it as written. It makes up to 180 seconds and no speech or singing. The runtime does not call it: `plan` with `provider: "auto"` reports `hub_soundgen` and submits nothing. Bring the finished WAV into the same library with [`import`](references/runtime.md#import-and-local-editing) on the computer that holds it, then edit, loop and review it like any other sound. If the skill or its connection is missing in this session, say what is missing.

Make one file per game event, so hits, swings and tails can be triggered, varied and mixed separately. Use a single timed clip only for a fixed sequence such as a cutscene.

Check two things as soon as a file arrives:

- **Every stage is there.** Request an action with several stages, such as latch, creak and thud, through timed `sections`. In a test on 2026-12-29, one sentence naming all three came back as a single clack; the same chest with three timed sections had all of them.
- **The level fits.** Quiet beds can arrive far too low: a rain ambience measured about -55 dBFS RMS. Raise it with `edit` instead of generating again.

### Songs with lyrics: ElevenLabs Music

A request for a song needs no provider name: `kind: "music"` with `instrumental: false` selects `music_v2_5`. Write the user's lyrics into the prompt word for word. If they gave none, write short lyrics that fit the scene, language and length, and show them with the result. Read [songs with lyrics](references/music.md#songs-with-lyrics) for the prompt and for checking what was actually sung. Mention that it used ElevenLabs credits. Without a key, name that as the blocker; do not deliver an instrumental instead.

### Voices: Gemini

Use `kind: "dialogue"` with `provider: "auto"`, or name `gemini` and `gemini-3.8-flash-tts`. `dialogue_role` (`character`, `narration`) records the use and no longer changes the provider. Keep the native source; unprocessed or other finishing stays available. A missing Gemini key calls for its setup, not another voice. Read [character-voices.md](references/character-voices.md) for setup, voice design, acting, finishing and archival.

Use natural conversational pacing unless the scene calls for a deliberate slowdown. Menace or vocal weight alone does not require slow delivery. Keep acting directions short; choose their language from accepted character/project results. Shape the performed outburst first; add room reverb or other dramatic effects as a separate edit when needed, preserving the source.

### ElevenLabs, by name or by your choice

Read [providers.md](references/providers.md) for access, models and limits. Name the provider in the request: `eleven_text_to_sound_v3` for effects and ambience, `music_v2_5` for music, `eleven_v3` for speech. `eleven_v4` needs an explicit request or an accepted v4 character; `eleven_v4_turbo` is a latency choice. ElevenLabs speech does not inherit Gemini's density finish.

Background music by name works the same way: “ElevenLabs로 배경음악” selects `music_v2_5` with `instrumental: true`. Prefer a callable, authenticated ElevenLabs plugin tool that supports the selected model and saving its output; otherwise the bundled runtime makes tracked calls to the same official API with a private key. Discover the actual tools; never invent a tool name or assume an installed plugin is authenticated. If neither is available, ask once for a private local key file, recording `key-status requested`, and never ask for the secret in chat. Do not downgrade a model to fit an old plugin. For music, see [music.md](references/music.md) for use evidence and review.

## Execute and preserve

The skill is linked to a shared runtime. Resolve this skill's real path; `scripts/audioctl.py` locates the runtime through that path and runs its isolated environment. Read [runtime.md](references/runtime.md) for setup, validated specs and commands. Saved jobs keep their model and voice when defaults change.

For first-time installation or work across Windows and SSH/Linux, read [execution and setup](references/execution-setup.md). Use the same wrapper with `--execution local` or `--execution windows`; inspect the chosen host's doctor/plan and keep that execution host with all job/asset IDs. A registered native runtime is preferred by auto; otherwise the existing SSH-to-Windows bridge remains available. Ask only for missing setup information, never API secrets in chat. For Windows execution from SSH, read [Windows bridge routing](references/windows-bridge.md), upload inputs and rewrite embedded paths before submission.

1. Prepare a bounded request. Match variants to the requested set; the CLI defaults to one take and `max_retries: 2` for transient HTTP generation failures. This covers recovery of the requested take, not extra creative variants. Local edits need no new generation.
2. Generate through one chosen transport, or import supplied, plugin or Hub audio; never generate again just to put a file in the library. Save provider/model, request IDs, raw codec and prompt/settings. For explicit HTTP 500/502/503/504 or temporary 429 from the runtime's own adapters, wait and retry the same failed take within its cumulative limit instead of stopping after the first error. Keep the same job, voice, prompt, model and host. Lost responses/timeouts without a confirmed HTTP error require reconciliation; reuse saved output before another POST. Follow [retries and recovery](references/retries.md), including budgets and permanent-error stops.
3. Use local trim, gain, fades, layer authoring or loop editing to fit the gameplay event. Preserve sources and create a new revision for changes. Edit from the WAV, never from its OGG copy. Conversion to 48 kHz WAV does not recover quality discarded by a compressed source.
4. Inspect measurements and **actually listen** when audio perception is available. Review repetitions and the relevant in-game context. Repair the observed problem and recheck the affected result. See [sound-design.md](references/sound-design.md) and [review-integration.md](references/review-integration.md).
5. Every delivered take comes as `master.wav` and `master.ogg`. Put the one that suits the target into the game ([WAV or OGG](references/review-integration.md#wav-or-ogg)); deliver both when the target is unknown.
6. Deliver named files and playback metadata, with separate numerical, listening, repetition and integration status. `manifest.json` marks finished export, not listening approval. If actual listening is unavailable, leave it unreviewed and provide playable previews for the user; never claim to have heard a waveform or transcript.

For animated 3D assets and effects from `3d-assets` or `game-vfx`, align sounds to observed contacts/actions and clip times. Audio cues are separate from mesh generation. Preserve existing animation and report cue metadata separately from tested engine integration.
