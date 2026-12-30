# Voices with Gemini

Use Gemini 3.8 Flash TTS when the user names Gemini, when a character already has a Gemini voice, or when the choice is yours and it [suits the job better](elevenlabs-voices.md#when-gemini-is-the-better-choice). It was the default for speech until 2026-12-29; the default is now [ElevenLabs v4](elevenlabs-voices.md). Write `provider: "gemini"` in the request. With `auto`, only a `gemini-…` model or a stored Gemini voice (`voice_…`) leads here; a prebuilt name such as `Kore` needs the provider. Preserve an accepted character’s provider/model/voice explicitly. Respect `only_local`. A missing Gemini key blocks this route for setup instead of silently switching providers. Flash-Lite is an explicit lower-cost alternative; do not silently switch an established voice's synthesis model. Gemini dialogue defaults to density finishing (밀도 강화), with the native performance retained separately.

## Setup

1. Create a project/key in [Google AI Studio](https://aistudio.google.com/api-keys).
2. On the execution host, save the key alone in `.secrets/gemini_api_key` under the shared runtime root. Alternatively use `GEMINI_API_KEY` / `GOOGLE_API_KEY`, or point `GEMINI_API_KEY_FILE` to an existing private file. This runtime checks `GEMINI_API_KEY`, then `GOOGLE_API_KEY`, then the file (the Google SDK's precedence differs). Do not put the key in requests, source, chat, or the browser. `doctor` reports presence, not successful authentication.
3. Use `gemini-voices` for a read-only access check. A successful list is not proof of generation quota; inspect actual rejection before changing account settings or retrying.

Core REST support uses the existing runtime dependencies; no GPU, ElevenLabs subscription, or additional Google SDK is needed. A Gemini consumer subscription is not this API's credential.

These commands require the updated runtime on the selected execution host. Synchronizing only the skill text to another host does not upgrade its Python runtime; see [execution setup](execution-setup.md).

Ordinary Flash TTS has a free tier. Link Cloud Billing to the key's project when paid capacity is needed. For unpublished scripts, note that free-service inputs/outputs can be used for product improvement, while the paid-service terms differ. Do not require payment without an actual access/quota need. The separate Voice Design creation price is not established by the speech output estimate below.

At the checked date, Flash TTS standard audio output is approximately **$0.00225 per 10 seconds**, plus text input, through 2026-12-31; published 2027 rates double. This is a planning figure, not a cost cap. Runtime `max_credits` is an ElevenLabs unit and cannot cap Gemini; a Gemini request with that field must block rather than pretend to enforce it.

Sources: [API key setup](https://ai.google.dev/gemini-api/docs/api-key), [billing](https://ai.google.dev/gemini-api/docs/billing), [pricing](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.8-flash-tts), [service terms](https://ai.google.dev/gemini-api/terms).

## Design once, direct each line

Keep two separate layers:

| Layer | Store/use |
| --- | --- |
| Character identity | Stable character name, voice design, observed ID/model/language, preview WAV and hash, observed expiry |
| Performance | Exact dialogue text, short situation-specific acting instruction, optional vocal tags, take/job IDs and rendered WAVs |

For a fictional persona, prefer **Voice Design**. Design permanent qualities (age range, timbre, regional accent, baseline cadence) in one or two sentences, and ask for “a full, steady voice at a natural pace” unless the character truly speaks otherwise; do not imitate a named real performer. Leave out what happens only sometimes, such as stammering when afraid or whispering gossip: that belongs in the direction of a line. Only a character who mostly shouts is [designed for shouting](#shouting-with-gemini). A description written for ElevenLabs is usually too long here. A design request is a separate remote creation, not a flag that should recreate a voice for every line. Write `provider: "gemini"` in the file.

```json
{
  "provider": "gemini",
  "name": "gregoriya-v1",
  "display_name": "광란의 그레고리야",
  "model": "gemini-3.8-flash-tts",
  "language_code": "ko-KR",
  "gender": "male",
  "prompt": "An adult male dark-fantasy stage jester with a resonant mid-low voice, a light dry rasp, precise Korean diction and measured theatrical cadence. His ordinary delivery is composed, intimate and unsettling."
}
```

```sh
uv run --no-sync python -m game_audio.cli voice-plan .work/voice-design.json
uv run --no-sync python -m game_audio.cli voice-create .work/voice-design.json
uv run --no-sync python -m game_audio.cli voice-show gregoriya-v1
```

[Who chooses](elevenlabs-voices.md#who-chooses) and [recording the choice](elevenlabs-voices.md#record-the-choice) work as with ElevenLabs, with these differences. Every design is stored at once and has a single sample. Make two that differ for a lead or when the user wants to choose, otherwise one, check [the sample](#the-sample-decides-how-every-line-sounds), and mark those not taken `rejected`. You do not choose what the sample says, so a loud or quiet moment may be missing from it: tell the user so when showing the candidates, and check it with the first such line after the choice.

### The sample decides how every line sounds

Google's API calls the returned `sample_audio` the “synthesizer prompt audio”: the voice takes its manner from it, in every later line. You cannot choose its words or replace it, only design again. So hear the whole sample before the first line, and design again under a new name, with a shorter description, when it

- speaks another language: 1 of 12 designs with `ko-KR` spoke Russian,
- stammers, sighs, whispers or stops after every word,
- has loud breaths, hiss or room sound,
- sounds like another role.

In a test on 2026-12-31 an audio-capable model rated samples for use as the model of all lines. Three from long descriptions with situational traits got 3, 4 and 3 out of 10, for stammering, pauses after every word, and breath with hiss; from two plain sentences the same characters got 8, 6 and 8. For two others the long description had given the better fit, so compare instead of trusting a formula.

The samples of two services say different words. To compare a Gemini voice with another one, let it speak the other sample's text, one request per tone, and join the parts.

### Remix an existing voice

To keep a character but change something lasting (older, rougher, brighter, livelier), remix it instead of designing from zero. Add `base_voice` with a prebuilt or stored voice ID, and let `prompt` describe **only what changes**, one or two traits at a time:

```json
{
  "provider": "gemini",
  "name": "gregoriya-older-v1",
  "display_name": "늙은 그레고리야",
  "base_voice": "REPLACE_WITH_OBSERVED_VOICE_ID",
  "prompt": "Slightly older, with a rougher edge and a slower everyday cadence."
}
```

`voice-plan` and `voice-create` take this file like a design. The result is a new, independent voice with its own ID and preview; the base voice is not changed. Language and accent stay with the base unless the prompt or `language_code` names another. Google requires a paid-tier project for remixing. A remix is a new identity: compare it with the base before replacing an accepted character. Use `instruction`, not a remix, for the emotion of a single line. Source: [voice remixing](https://aistudio.google.com/docs/voice-remixing).

### Use the voice

Use the returned actual `voice_id` for subsequent dialogue. A prebuilt voice selected from `gemini-voices` is also usable when custom design is unnecessary. Keep accepted and exploratory voices distinct; change the local version name when deliberately redesigning, retaining earlier records.

```json
{
  "name": "gregoriya-warning",
  "kind": "dialogue",
  "dialogue_role": "character",
  "provider": "gemini",
  "model": "gemini-3.8-flash-tts",
  "voice_id": "REPLACE_WITH_OBSERVED_VOICE_ID",
  "language": "ko",
  "prompt": "문을 닫아. <short pause> 아직 우리 공연은 끝나지 않았어.",
  "instruction": "quiet, amused and menacing",
  "dialogue_processing": "auto",
  "purpose": "boss encounter warning",
  "acceptance": ["clear Korean words", "recognizable character", "quiet menace without a different speaker"],
  "playback": {"intent": "once", "spatial": "3d"},
  "export": {"sample_rate": 48000, "channels": "mono", "subtype": "PCM_24"}
}
```

**Give every line an `instruction`, an ordinary one too**: who is addressed and in what attitude, such as `teaching his young apprentice, gruff but fond`. An empty one leaves the voice in the manner of its sample. In a blind test on 2026-12-31, one take each, five characters spoke an ordinary line at 6.6 out of 10 without a direction, at 7.6 with one, and at 8.1 with one and a voice from a plain description. A sixth, whose sample was good from the start, fell from 9 to 6.5 with the direction, so compare by ear when a line matters.

Run `plan`, `generate --async`, then inspect the returned job. Omit duration: delivery controls length. The runtime sends `prompt` as the literal transcript and `instruction` as `speech_metadata.style`, not as spoken direction. Keep momentary vocal events in English angle-bracket tags (`<laugh>`, `<gasp>`, `<short pause>`). Avoid changing age/gender/accent in each acting instruction. Do not repeat a long character biography or "keep identical timbre" instruction on every line.

Default to a natural conversational pace; request slow, deliberate speech only when the scene needs it. For pace comparisons, preserve voice, exact transcript and finishing, then vary only the short instruction. For direction-language comparisons, translate equivalent instructions while keeping spoken language separate. Write the direction in Korean or English; a [small test](#shouting-with-gemini) with a shouted Korean line showed no clear difference. If only the pace is wrong, add a short phrase to the attitude, such as “자연스러운 대화 속도로, 쉼은 짧게”. Keep source audio at its generated speed.

### Shouting with Gemini

First settle the tone as described in [strong emotion and shouting](elevenlabs-voices.md#strong-emotion-and-shouting); in our tests it changed the result more than the tag or the language of the direction did. Judge the takes as in [listening to a spoken line](review-integration.md#listening-to-a-spoken-line). For Gemini:

- **Direction.** Write the action in `instruction` as one short phrase, such as `blurting out in sudden shock, both sentences rushing out in one breath, loud`. `every word clear` slows a warning down. Do not explain the scene in several sentences; Google warns that long directions cause drift. `instruction` applies to the whole request, so when the emotion changes within a line, such as calm words and then a shout, Google recommends separate turns: make one request per part and join them.
- **Tags.** Put a tag where it should happen: `<shout> 뒤로 물러나, 다리가 무너진다!`. `<gasp>` delayed the warning in the test, and `<pant>` or `<heavy breath>` probably do the same, so leave them out when the first word must come at once. Other tags are `<scream>` and `<cry>`; keep tags in English for Korean lines too.
- **Voice.** A voice described as calm, ceremonial, reassuring or narrating resists shouting. Design one for the job (“…is used to shouting at full force over noise”) or remix the character's voice.

Observed on 2026-12-29 in the same test, Korean, first tone. The rater was an audio-capable model whose scores for one file moved by up to 4 points between sessions, so read only the large differences:

- **Tags**, 4–6 takes each: `<shout>` 8.6, no tag 7.0, `<gasp>` 5.0, `<gasp> <shout>` 4.5.
- **Language of the direction**, the same content in English and Korean, 3 takes each: 7.7 and 7.5 for a short direction, 6.3 and 6.3 for a long one.
- **Words.** A consonant was heard differently in 5 of 6 takes (“무러진다”, “취로”). ElevenLabs v4 had one false start in 4.

At equal loudness, takes with and without the density finish scored the same in this test. The finish does leave shouts about 2–4 dB quieter than the source, so set the level in the game mix or with `edit`.

For a furious one-word outburst, direct onset, vocal intensity and release in the performance. Keep dry dialogue and later reverb/pitch/layer effects separate so room effects cannot mask weak acting or be mistaken for model ability.

For multiple custom characters, synthesize each turn individually and mix locally. Single-request multi-speaker support is limited to two prebuilt voices. Archive the native 24 kHz mono PCM16 WAV; a 48 kHz PCM24 delivery is a conversion, not additional source detail. Seeds are not sent by this adapter.

Sources: [Voice Design](https://ai.google.dev/gemini-api/docs/voice-design), [TTS and acting controls](https://ai.google.dev/gemini-api/docs/speech-generation).

## Preserve identity and handle expiry honestly

The private `.assets/voices/` archive retains the design or remix request, provider response, ID, preview and hashes. Each name is an immutable version. Keep finished lines and accepted neutral anchors too. The planner finds local profiles by voice ID and binds the verified profile hash to the job. Retain records of deleted voices and select a reviewed successor rather than silently replacing the voice.

A stored custom voice expires **one year after its last use**, not after its creation: every synthesis and every remix based on it moves the date. An unused voice is deleted. Prebuilt voices do not expire, and a project holds **200 stored voices**. The date in the creation record is therefore only the earliest one. `gemini-voice ID` reads the current date and keeps it beside the local profile, where `voice-show` displays it with the time it was checked. When the last known date has passed, planning asks Google once and blocks only if the voice is really gone. For a character that is resting, one short line within the year keeps the voice. A deleted voice cannot be rebuilt from the same prompt.

Saved generated WAVs remain useful production assets and comparison anchors. **Do not promise to restore the same voice from those WAVs.** Current Voice Replication requires reference and consent recordings from the same real adult. Synthesized character audio and synthesized consent are not a supported substitute. After a deletion, a newly designed voice requires new comparison and approval of identity. This runtime implements voice design and remixing, not replication.

Sources, checked 2026-12-29: [Voices API](https://aistudio.google.com/api-reference/voices), [lifetime and limits](https://aistudio.google.com/docs/speech-generation), [replication requirements](https://ai.google.dev/gemini-api/docs/voice-replication).

## Receipts and useful tests

Synthesis saves each attempt before POST and retries transient HTTP failures up to two times by default; see [retries and recovery](retries.md). An explicit HTTP 500 is eligible for retry, not automatically an uncertain result. Separate voice creation retains its single-creation boundary. Reuse completed files and saved responses. Reconcile lost responses before resubmitting; do not switch provider, rename a voice or delete receipts to bypass a limit. The same prompt alone cannot prove that a remote voice is the original result.

For an initial audition, design one character and generate three deliveries of the same short sentence (neutral, hushed threat, anger), plus one laugh-led line. Compare identity stability, Korean pronunciation, direction leakage, the requested emotion, and clean starts/tails. Expand only based on the user's feedback. File checks and mock tests do not establish listening quality; keep listening unreviewed until actually heard. The helper `scripts/gemini_character_demo.py` prepares and resumes this bounded test without duplicate jobs.

When speech sounds muffled or overly textured, inspect the native provider WAV before changing the player or applying enhancement. Check the submitted voice ID/style, sample rate, clipping and delivery hashes. First try the same short text with an empty style to separate a bad take or acting direction from the voice design. If the design is deliberately gravelly, breathy or dark, compare a separately versioned clear voice with simpler permanent traits; retain the original identity and label the redesign. Add emotions through short directions after the neutral baseline. Resampling 24 kHz audio to 48 kHz cannot restore missing detail. Automated transcription can check words, but cannot establish pleasant timbre or substitute for the user's listening review.

## Default finish and comparisons

For Gemini dialogue, `dialogue_processing: "auto"` selects **density**: gentle EQ and adaptive 2:1 RMS compression, followed only by negative gain if needed for -1.2 dBTP headroom. The generation job keeps the original `revision` and exposes finished child revisions in `delivery_revisions`, with processing job IDs in `finishing_jobs`. Deliver the finished child and retain the native provider WAV. Other providers' `auto` behavior stays unprocessed. This preference was selected for dialogue consistency, not as a claim that every Gemini take needs the same repair.

Use `dialogue_processing: "none"` when the user asks for an unprocessed take or a controlled source comparison. `density` explicitly requests this finish, including for another dialogue provider when wanted. For an existing performance, use [finish-dialogue](runtime.md#dialogue-density-finishing) rather than regenerating; its low-shelf/presence gains can be adjusted per voice. When comparing to the untreated performance, obtain it from the preserved generation revision.

For a requested alternative, compare the same performance with gentle per-line EQ or small-level/detail enhancement at verified equal loudness. Detail enhancement is a separate local authoring recipe, not a supported `dialogue_processing` enum or `finish-dialogue` preset. Save filter settings, original voice/job/manifest hashes and a new child/import revision with explicit processing provenance. Begin each alternative from the original performance rather than stacking finished presets. Preserve pitch, timing, breaths and dynamic intent; do not apply strong high-frequency boosts or denoising automatically. A low-energy gap is not proof of noise-only audio, and EQ cannot reconstruct unclear phonemes. Keep listening quality unreviewed until actually heard; revert or adjust density when the result harms the performance.

The matched preview level used in an audition is not the production loudness target. Measure the rendered comparison files rather than assuming the normalization filter reached its target; see [review integration](review-integration.md).

## Comparison helper

To compare Gemini with ElevenLabs on request, choose an observed suitable ElevenLabs voice ID and pass `--eleven-voice-id ID` to `prepare`. New batches create four Gemini and four Eleven v4 takes with equivalent words and provider-specific acting syntax. They are different voices, not a controlled same-speaker benchmark. Batches prepared earlier keep their saved model. `prepare`/`collect` do not generate; `generate` uses paid APIs when applicable. Repeated `generate` reuses saved jobs and stops at ambiguous submission state.

```sh
uv run --no-sync python scripts/gemini_character_demo.py prepare --directory .work/character-demo --eleven-voice-id OBSERVED_ID
uv run --no-sync python scripts/gemini_character_demo.py generate --directory .work/character-demo
uv run --no-sync python scripts/gemini_character_demo.py collect --directory .work/character-demo --catalog .assets/deliveries/themepark-comparison-20260915/catalog.json
```

After collection, the existing optional loopback player shows these under `/?category=dialogue`, with original and volume-matched previews. Preserve the native audio and note the source-format difference: this adapter receives native WAV from Gemini, while the existing ElevenLabs route receives MP3 before local WAV conversion.

If the provider audio was downloaded but integer export would clip after resampling, the demo collector can finish it locally: import the preserved raw as FLOAT, measure, then apply only enough negative gain for -1 dBFS sample headroom in a new PCM24 edit. It records both local jobs and the original failed export; it does not submit another generation or repair distortion already present in the source.
