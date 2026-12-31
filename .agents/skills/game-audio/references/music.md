# Music: tools, songs and comparison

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

API model/format details are in [providers.md](providers.md). Current source references, songs checked 2026-12-29: [Eleven Music API](https://elevenlabs.io/docs/api-reference/music/compose), [music prompting](https://elevenlabs.io/docs/overview/capabilities/music/best-practices).
