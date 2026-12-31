# Music: tools, songs, comparison and rights

Instrumental music defaults to the `hub-soundgen` skill (up to 180 seconds, no singing). Songs with lyrics go to ElevenLabs Music v2.5. ElevenLabs also makes instrumental music when the user names it or leaves the choice to you. [SKILL.md](../SKILL.md#choose-the-tool) owns that decision. Selection does not approve the resulting music or loop.

Check relevant saved user feedback under `.assets/music-feedback/` for the requested purpose. Keep feedback scoped to the actual scene and candidate set; unspecified listened takes/ranges must remain unspecified. A reported style mismatch can guide the next choice without claiming that the alternative passed listening review or that the whole model is inferior.

For ElevenLabs music, select `music_v2_5` and follow [model/transport selection](providers.md#music-v25-model-and-transport). Plugin examples using v2 do not override this choice. Existing v2 comparison audio keeps its original model label; generate a new revision only when another take is requested. A plugin's additional music editing/stems tools may be useful when actually available and requested. Record which operation/model was used.

## Songs with lyrics

Set `kind: "music"` and `instrumental: false`; `provider: "auto"` then selects ElevenLabs `music_v2_5`. See the [request example](runtime.md#song-with-lyrics). Style and lyrics share one prompt of at most 4,100 characters, so count both.

1. **Describe the sound first:** genre, tempo, mood, instruments, lead voice (gender, age, tone, solo or group) and the language to sing in.
2. **Then give the lyrics** under labels such as `[Verse]` and `[Chorus]`. Copy the user's words exactly. Lyrics you wrote yourself are delivered as text next to the audio, marked as yours.
3. **Fit the length.** Long lyrics in a short piece get rushed or dropped. For a short jingle or tavern song, one verse and one chorus are usually enough. Cues such as “lyrics begin at 8 seconds” or “instrumental only after 35 seconds” place the voice.
4. **Use original words.** Do not reproduce existing songs or imitate a named artist.

The model treats the prompt as direction: it may change, repeat or skip words. Compare the sung words with the lyrics by [listening](review-integration.md#listening), or by transcription when nobody can listen, and report differences. Transcription does not judge the singing. Placing each line exactly needs ElevenLabs' composition plan, which this runtime does not send; use an available plugin or SDK operation if the user needs it.

## Comparing tools

When the user wants a comparison, use the same brief, duration and take count for `hub-soundgen` and ElevenLabs, [import](runtime.md#import-and-local-editing) the Hub result, and compare both raw output and an honestly recorded amount of finishing. Labels in `audition` hide provider names in the audible sequence but are not a full randomized/blinded experiment. Optional loudness matching affects only preview copies; it is not a target for all final music. Eleven Music prompt mode does not accept a seed.

Listen for timbre/artifacts, style, repeated-play fatigue, recognizable unwanted vocals, harmony/rhythm at the join, useful phrasing, gameplay masking and the actual time/cost of repair. A numerically small boundary jump cannot prove a musical loop. Test transitions in time and context, including return transitions when the game needs them. Record original take hashes, provider/model, requested and actual duration, cost, edit settings, actual listened ranges and findings. A small trial guides choices for these uses and is not a general quality ranking. Never change a running job's provider.

## Rights and provenance

Check OpenAI's current terms for the actual use before releasing `hub-soundgen` music; nothing here records them. For delivered music, keep a dated copy of the relevant terms beside the generation provenance, with the source URL. Older files made with the removed local models (ACE-Step 1.5, Stable Audio 3) keep their recorded model, license evidence and labels.

## Eleven Music eligibility

Check the terms for the actual generation service, model and plan. For ElevenCreative/plugin/API music, the [model-specific terms](https://elevenlabs.io/eleven-music-model-specific-terms) (updated 2026-05-26, checked 2026-09-15) cover v1/v2 model families including minor updates unless separately designated; selecting `music_v2_5` alone does not establish different rights. They exclude Studio Games from Self-Serve plans, including Creator, Pro and Business, and from Enterprise Music Lite. Section 5(g) defines Studio Games as games that are both monetized (sale, advertising or other monetization) and available through more than one platform. It is not a studio-size or USD-1-million revenue test. The public text does not clarify whether platform means an OS, hardware ecosystem or storefront; do not declare Steam-plus-another-store eligible without clarification of that actual release. Full Enterprise Music has broader media rights. A paid subscription alone does not settle this eligibility. A single-platform monetized game is not excluded by that definition alone, but applicable plan eligibility and other terms still matter.

The separate [ElevenMusic website/mobile service terms](https://elevenmusic.io/terms-of-use) were updated 2026-09-11. Sections 1(b)-(c) permit external commercial use of New Songs (generated without incorporating/referencing Uploaded Music or another user's identity): Free requires attribution, Pro does not; digital music streaming distribution requires creation on Pro. Adaptations remain restricted to that service. That public text does not contain the same Studio Games exclusion, and preserves creation-time output rights despite later plan/terms changes, subject to applicable supplemental terms. Its scope is elevenmusic.io and its mobile app. Do not apply it automatically to outputs from the ElevenCreative plugin/API or assume an ElevenLabs Creator plan is this separate service's Pro plan. Do not switch services or regenerate just to reinterpret an existing asset's license.

Preserve the applicable terms URL/date and service route beside the output. Generation and release eligibility are separate: missing release evidence does not block ordinary requested creation or private comparison. Keep unverified rights marked unverified and check the applicable actual-use conditions when making a release/integration decision. Do not repeatedly ask the same licensing question for each take or treat suspected documentation lag as an official confirmation.

In `audio-system.local.json`, `elevenlabs_music_eligible` plus `elevenlabs_music_evidence` records the checked purpose, plan/permission and source/date. These fields record evidence, not a license grant. Do not set them merely because an API key is present or a POST works. Explain a concrete restriction if it affects the requested candidate and continue applicable alternatives.

For a narrower one-off use already established in the conversation, put `music_eligibility_evidence` in the music request (`auto` or `elevenlabs`) instead of broadening global settings. The plan and saved selection record either that evidence or `unverified`; this is not a generation gate. Record the actual purpose and source/date. A private comparison test record does not approve use in a released game; do not carry it into a release request as release permission.

API model/format details are in [providers.md](providers.md). Current source references, songs checked 2026-12-29: [Eleven Music API](https://elevenlabs.io/docs/api-reference/music/compose), [music prompting](https://elevenlabs.io/docs/overview/capabilities/music/best-practices).
