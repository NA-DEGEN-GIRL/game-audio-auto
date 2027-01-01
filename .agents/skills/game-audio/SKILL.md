---
name: game-audio
description: Create, edit and review game audio such as effects, ambience, background music, songs with lyrics, character voices, variations, loops and animation cues, or explain the options. Defaults are hub-soundgen for effects, ambience and instrumental music, and ElevenLabs for voices (Eleven v4) and songs; short, frequent sounds such as steps, hits and clicks are first looked up among free recordings. Designs a separate voice per character. The user can name ElevenLabs for any sound, Gemini or the local model for voices, or leave the choice to the agent. Accepted voices are kept.
---

# Game Audio

Create sounds that work in the requested game: recognizable actions/materials, useful timing, consistent space and character, and convincing repeated playback. A successful model call alone does not establish those qualities.

## Quick help

For `$game-audio 설명서`, usage/help, or a reminder of available options, read [quick manual](references/quick-manual.ko.md) and give a short Korean guide with the defaults, relevant options and a few request examples. Help alone does not authorize generation, key inspection, network calls or installation. If the same request also asks for actual work, answer the relevant help and continue that authorized work.

## Start with the actual use

Inspect supplied assets and the relevant game/project context. Establish the event, material/action, sonic style, listening distance, duration or timing window, repetition pattern and delivery target. Infer routine choices; ask only about choices that materially change the result. Preserve explicit provider, voice, budget and local-only preferences. A request only to listen to or compare recordings belongs to the `hub-audio-understanding` skill; come back here to edit, remake or file them.

Use one coherent sound brief across a related set. Short action cues usually need a clear onset and a complete decay. Choose dry or spatial recording according to the target game's mixing/reverb, not a universal rule. Do not force an engine or build a viewer for a file request.

## Choose the tool

| Sound | Default | Also available |
| --- | --- | --- |
| Short, simple, frequent effects that need several recordings: steps, hits, swings, pickups, clicks | [Free recordings](references/free-sounds.md) first, then `hub-soundgen` | ElevenLabs Sound Effects v3 |
| Other effects, Foley, UI themes, heavy impacts, creatures, wordless cries | `hub-soundgen` | ElevenLabs Sound Effects v3, free recordings |
| Ambience | `hub-soundgen` | ElevenLabs Sound Effects v3 with loop intent, free recordings |
| Instrumental background music | `hub-soundgen` | ElevenLabs Music v2.5 |
| Songs with sung lyrics | ElevenLabs Music v2.5 | None: `hub-soundgen` does not sing |
| Any spoken words: characters, NPCs, bosses, narration | ElevenLabs Eleven v4 | Gemini 3.8 Flash TTS with density finishing (밀도 강화); the [local model](references/local-voices.md) ZONOS3-Small |

How the user put it decides how far you may choose:

| The user | What to do |
| --- | --- |
| Names a tool, model or voice, or asks for free recordings (“무료 소리로”) or newly generated ones | It is binding for the sounds it was said about and only those: “ElevenLabs로 배경음” leaves the effects on their default. If it cannot make them, say so; do not replace it. |
| Says nothing about tools | Use the default at once, without asking. If it cannot make the sound, say why and name the tool that can; do not switch on your own. |
| Leaves it to you (“알아서 해줘”, “네가 골라”) | [Choose yourself](#when-the-choice-is-yours), sound by sound, from both columns. The default has no priority, nothing has to fail first, and you need not ask. Say in one line what you used and why. |
| Says “로컬로” or wants local models only | Speech in Korean or English: [local voices](references/local-voices.md). For every other sound none is offered; say so, do not install one, and offer [free recordings](references/free-sounds.md) for effects and ambience. Importing and editing still work. The setting `only_local` blocks all generation by this runtime, and `hub-soundgen`, `hub-audio-understanding`, plugins and online lookups are then out too, and of the free recordings only those already downloaded can be used; local speech runs on the operator's own server and stays available. |
| Has already accepted a voice or sound | Keep its provider, model and voice, whatever the current default is. |

A refusal, a blocked prompt or an unknown outcome is never a reason to send the same sound to another tool. Split a mixed request, such as a boss with a line, a hit and music, by the table and keep one brief across the parts.

### When the choice is yours

Pick what suits each sound. There is no general quality ranking between these tools, so do not claim one; for speech see [when Gemini is the better choice](references/elevenlabs-voices.md#when-gemini-is-the-better-choice).

- **Company:** a sound that joins an existing set, theme or character usually belongs with the tool that made the others.
- **Length and shape:** `hub-soundgen` makes up to 180 seconds and can place events in timed sections. ElevenLabs effects run 0.5–30 seconds from at most 450 characters and can be requested as a loop. ElevenLabs Music runs 3–600 seconds.
- **Number:** a set of six or more steps or hits is often ready-made among the free recordings, while a generator makes each take anew. Events with connected stages and specific scenes came out better generated.
- **Feedback:** what the user liked or rejected for this kind of sound counts more than a general preference.
- **Cost:** `hub-soundgen` uses the connected OpenAI login's allowance, ElevenLabs its own credits. When both fit equally well, save the credits. The local model uses none. Prices and terms of use are not kept in this skill; look them up at the provider only when the user asks.
- **Weight of the part:** for minor parts in standard Korean, such as guards, shopkeepers and guide lines, the [local model](references/local-voices.md) is good enough by the owner's ear. Leads, key scenes and dialects stay with ElevenLabs or Gemini.

A finished take that misses the brief may be remade once with the other tool, except a character's lines, which stay with the character's voice. Keep to the requested number of delivered sounds, and add no subscription or unrequested variants.

### Short, frequent sounds: free recordings

Read [free-sounds.md](references/free-sounds.md) before the first search. `free-search` finds sets by name, `free-get` downloads and measures them, `free-import` brings the chosen takes into the library with their address and credit line. File names mislead, so a set is heard before it is chosen. Take one event's recordings from one pack, and generate when nothing convinces after a few searches. How many recordings a sound needs is in [repeated sounds](references/sound-design.md#repeated-sounds).

### Effects, ambience and instrumental music: hub-soundgen

The `hub-soundgen` skill owns the route, inputs, limits and recovery; follow it as written. It makes up to 180 seconds and no speech or singing. The runtime does not call it: `plan` with `provider: "auto"` reports `hub_soundgen` and submits nothing. Bring the finished WAV into the same library with [`import`](references/runtime.md#import-and-local-editing) on the computer that holds it, then edit, loop and review it like any other sound. If the skill or its connection is missing in this session, say what is missing.

Make one file per game event, so hits, swings and tails can be triggered, varied and mixed separately. Use a single timed clip only for a fixed sequence such as a cutscene.

Check two things as soon as a file arrives:

- **Every stage is there.** Request an action with several stages, such as latch, creak and thud, through timed `sections`. In a test on 2026-12-29, one sentence naming all three came back as a single clack; the same chest with three timed sections had all of them.
- **It is the right sound, at a usable level.** Quiet beds can arrive far too low: a rain ambience measured about -55 dBFS RMS. Before you raise, loop or mix such a file, find out what it is: `audition FILE --target-lufs -23 --output COPY` makes a louder listening copy and leaves the master alone; have that copy heard without saying what it should be. If it is something else, change the prompt and make a new one. If it is the right sound, keep it and raise it with `edit`; a low level alone is no reason to generate again. `edit` refuses a gain that would clip, as with a few loud pops over a very quiet fire: turn the pops down first, in a step of its own that you note. In a test on 2027-01-01 the listener named all four such copies: two fires, one rain, and one “rain” that was really clatter and murmur.

### Songs with lyrics: ElevenLabs Music

A request for a song needs no provider name: `kind: "music"` with `instrumental: false` selects `music_v2_5`. Write the user's lyrics into the prompt word for word. If they gave none, write short lyrics that fit the scene, language and length, and show them with the result. Read [songs with lyrics](references/music.md#songs-with-lyrics) for the prompt and for checking what was actually sung, and [ElevenLabs access](#elevenlabs-access) for the route. Mention that it used ElevenLabs credits. Without a key, name that as the blocker; do not deliver an instrumental instead.

### Voices: ElevenLabs v4

Read [elevenlabs-voices.md](references/elevenlabs-voices.md) before the first line. Use `kind: "dialogue"`; for new speech `provider: "auto"` selects `eleven_v4`. For a character write its provider, model and `voice_id` together. Set `language` when the line is not Korean, since it defaults to `ko`. In short:

1. **Voice first.** Keep an accepted one. Give each named character its own designed voice (`voice-create`, listen to the previews, `voice-keep`); take a native speaker from `library-voices` for passers-by and narration. Before storing a new voice or making its lines, follow [who chooses](references/elevenlabs-voices.md#who-chooses); the user may have to answer first. Then record the choice and tell the user why that voice was taken. Never use an English speaker for a Korean line because it happens to be in the account.
2. **Tone second, for every line.** Work out who hears the line, from how far, and what the speaker is doing at that moment, and say it in a short direction. An ordinary line needs one too, such as `[blunt, businesslike]`; without it the line can sound read from a textbook. A clear, loud take in the wrong tone is still wrong. For shouting, panic or crying, with either provider, read [strong emotion](references/elevenlabs-voices.md#strong-emotion-and-shouting).
3. **Directions are English `[tags]` inside `prompt`** that say what the voice does, before the words they apply to: `[whispering, amused] …`. Keep them short, use a natural pace unless the scene asks for less, and leave `instruction` empty.
4. **Takes.** One for calm lines, three in total for a shouted or otherwise key emotional one. Check the feeling and every word as in [listening to a spoken line](references/review-integration.md#listening-to-a-spoken-line), throw out the takes that fail, and deliver one of the rest without asking. If those are about equal, say so instead of calling one the best, and do not make more to gain a point ([choosing among takes](references/review-integration.md#choosing-among-takes)). The user chooses only if they asked to. If you cannot hear them, `hub-audio-understanding` can; if nobody can listen, deliver all three as unreviewed for the user to choose. A limit the user sets on takes or credits wins.
5. **Script.** Speak the user's words exactly. If they gave none, write short lines that fit and show them with the result.

`dialogue_role` (`character`, `narration`) records the use and does not change the provider. Make the performance first; add reverb or other effects as a separate edit. A missing key calls for its setup, not another tool. For the choice between plugin and runtime see [ElevenLabs access](#elevenlabs-access).

**Gemini**, by name, for a character that already has a Gemini voice, or by your choice: set `provider: "gemini"` and follow [gemini-voices.md](references/gemini-voices.md). Its directions go into `instruction` and `<tags>`, and its default finish is density. Listen to the design sample before making lines: every line imitates it.

**Local**, by name, for a character that already has a local voice, or by your choice for minor parts: follow [local-voices.md](references/local-voices.md). `comfy-bridge speech` makes the takes outside this runtime, and `import` brings the chosen one in. Accent and liveliness come from the saved recording: a dialect needs a recording that speaks it, and voices made from a description act more weakly.

### ElevenLabs for other sounds, by name or by your choice

Name the provider in the request: `eleven_text_to_sound_v3` for effects and ambience, `music_v2_5` for music. “ElevenLabs로 배경음악” selects `music_v2_5` with `instrumental: true`; see [music.md](references/music.md) for review.

### ElevenLabs access

This applies to speech, songs and every other ElevenLabs sound; models and limits are in [providers.md](references/providers.md). With a private key in place use the bundled runtime: it records every request, keeps to a credit limit, resumes interrupted jobs and knows the character voices. Use a callable, authenticated ElevenLabs plugin tool when there is no key, or for something the runtime cannot do, if it supports the selected model and saving its output; then `import` the file. Discover the actual tools; never invent a tool name or assume an installed plugin is authenticated. If neither is available, ask once for a private local key file, recording `key-status requested`, and never ask for the secret in chat. Do not downgrade a model to fit an old plugin.

## Execute and preserve

The skill is linked to a shared runtime. Resolve this skill's real path; `scripts/audioctl.py` locates the runtime through that path and runs its isolated environment. Read [runtime.md](references/runtime.md) for setup, validated specs and commands. Saved jobs keep their model and voice when defaults change.

For first-time installation or work across Windows and SSH/Linux, read [execution and setup](references/execution-setup.md). Use the same wrapper with `--execution local` or `--execution windows`; inspect the chosen host's doctor/plan and keep that execution host with all job/asset IDs. A registered native runtime is preferred by auto; otherwise the existing SSH-to-Windows bridge remains available. Ask only for missing setup information, never API secrets in chat. For Windows execution from SSH, read [Windows bridge routing](references/windows-bridge.md), upload inputs and rewrite embedded paths before submission.

1. Prepare a bounded request. Match variants to the requested set; the CLI defaults to one take and `max_retries: 2` for transient HTTP generation failures. This covers recovery of the requested take, not extra creative variants; the three takes of a key emotional line are the only exception. Local edits need no new generation.
2. Generate through one chosen transport, or import supplied, free, plugin or Hub audio; never generate again just to put a file in the library. Save provider/model, request IDs, raw codec and prompt/settings. For explicit HTTP 500/502/503/504 or temporary 429 from the runtime's own adapters, wait and retry the same failed take within its cumulative limit instead of stopping after the first error. Keep the same job, voice, prompt, model and host. Creating or keeping a character voice is never retried this way; follow `voice-show`. Lost responses/timeouts without a confirmed HTTP error require reconciliation; reuse saved output before another POST. Follow [retries and recovery](references/retries.md), including budgets and permanent-error stops.
3. Use local trim, gain, fades, layer authoring or loop editing to fit the gameplay event. Preserve sources and create a new revision for changes. Edit from the WAV, never from its OGG copy. Conversion to 48 kHz WAV does not recover quality discarded by a compressed source.
4. Inspect measurements, then **have every take heard before you deliver it**. If this session cannot hear audio files, hand them to the `hub-audio-understanding` skill, several in one call; sound that must fit a picture goes to `hub-video-understanding`. [Listening](references/review-integration.md#listening) says who listens and what to ask for effects, loops, music and speech. Review repetitions and the relevant in-game context. Repair the observed problem and recheck the affected result. See also [sound-design.md](references/sound-design.md).
5. Every delivered take comes as `master.wav` and `master.ogg`. Put the one that suits the target into the game ([WAV or OGG](references/review-integration.md#wav-or-ogg)); deliver both when the target is unknown.
6. Deliver named files and playback metadata, including [limits and gaps](references/sound-design.md#crowded-scenes) for frequent sounds and every credit line a recording needs, with separate numerical, listening, repetition and integration status. `manifest.json` marks finished export, not listening approval. Name who listened: you, the Hub's listener or the user. If nobody could, leave it unreviewed and provide playable previews; never claim to have heard a waveform or transcript.

For animated 3D assets and effects from `3d-assets` or `game-vfx`, align sounds to observed contacts/actions and clip times. Audio cues are separate from mesh generation. Preserve existing animation and report cue metadata separately from tested engine integration.
