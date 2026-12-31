# Voices with the local model

ZONOS3-Small speaks Korean and English on the operator's own GPU server, through the [`comfy-bridge`](https://github.com/NA-DEGEN-GIRL/comfy-bridge) command. It costs no credits and needs no key. This runtime neither contains the model nor calls it: the bridge makes the takes, you choose, and [`import`](#into-the-library) brings the chosen one into the library.

Use it when the user asks for it (“로컬로”, “로컬 음성으로”), when the character already has a local voice, or when the choice is yours and the part suits it. If nothing was said about tools, speech stays with [ElevenLabs v4](elevenlabs-voices.md).

| Suits | Does not suit |
| --- | --- |
| Passers-by, guards, shopkeepers, crowd replies, system and guide lines, drafts, many plain lines | Leads and key scenes |
| Standard Korean, plain English; a dialect if you have [a recording that speaks it](#a-voice-from-a-recording) | A dialect from a description only: the accent stays faint |
| Calm to moderately strong lines, shouts | Whispers and tears that carry a scene |

A named tool is binding: if the user wants a lead or a dialect in the local voice, make it, and say in one line what is likely to be weaker.

**The saved recording decides most of the result.** The model carries its accent and liveliness into every later line. The figures below come from blind listening on 2026-12-31 with bridge 1.17.0 by one audio-capable model, out of 10. With voices that the local model had made from a description, on 36 Korean lines of six characters, one take each:

| | Local, own voices | ElevenLabs v4 |
| --- | --- | --- |
| Acting: ordinary, laugh, shout | 5.9, 6.3, 7.2 | 8.5, 9.5, 9.7 |
| Acting: whisper, tears | 6.0, 5.8 | 7.7, 8.2 |
| Naturalness, all lines | 6.8 | 8.6 |
| Breaths, pauses and noise that disturb (lower is better) | 1.1 | 2.0 |

The voice held: 71 of 72 takes were nearest to their own character, and the other one was a shout. Now and then a consonant is blurred (“창병” heard as “상병”), so compare the words of every take.

The same lines, directions and seed with a livelier recording as the saved voice, cut from each character's ElevenLabs sample:

| | Local, own voice | Local, that recording | ElevenLabs v4 |
| --- | --- | --- | --- |
| Busan accent: ordinary lines and laugh | 2.2 | 8.2 | 8.0 |
| Busan accent: shout, whisper, tears | 3.0, 3.0, 2.5 | 6.5, 3.0, 4.5 | 6.5, 9.0, 5.5 |
| Acting, the Busan character | 5.4 | 7.6 | 8.9 |
| Acting, four others: ordinary | 6.4 | 6.6 | 8.4 |
| Acting, four others: laugh, whisper, tears | 6.6 | 8.2 | 8.7 |
| Disturbing breaths and pauses, four others (lower is better) | 1.1 | 2.2 | 2.2 |

So a faint accent or flat acting is first a question of the saved recording, not of the direction. One of the five characters did not improve.

## Before the first line

`comfy-bridge version` must show 1.17.0 or later, and `comfy-bridge capabilities` must list `speech`. If the command is missing or the server cannot be reached, name that as the blocker. Do not install a model here and do not switch to another tool. Run the commands on the computer that holds this runtime, from its root, so that `import` finds the files.

The bridge owns models, GPU choice and recovery; follow its own guide when it differs from this page.

- **One submission per line.** `--submit-only` prints the job ID; note it, then `fetch` it. After an interruption use `status ID` or `fetch ID`; `recent` lists earlier IDs. Never send the same line again because an answer was lost.
- **Limits.** One speaker, 1–300 characters of text including tags, up to 500 characters of direction. Write numbers and abbreviations as they are spoken: `두 그릇`, not `2그릇`. Split long speeches at natural pauses.
- **Keep the fetched folders.** Saving a voice needs each WAV beside its `receipt.json`.

### What the bridge adds

It wraps every direction in fixed words; `info.sampling.instruction` in the receipt shows the result:

```text
A single voice speaking Korean. YOUR DIRECTION Clean, dry studio dialogue. One voice only, no music or sound effects.
```

`--voice female` and `male` change the start to “A female voice” and “A male voice”. Age, accent and character are yours to describe. If a receipt still says “native Seoul Korean”, the server runs an older worker than your command: report that, since it works against any dialect. End your direction with a period, or it runs into the next sentence.

## A line for a passer-by

Describe the speaker and the moment together. Without a reference every take may be a different person.

```sh
comfy-bridge speech "성문은 해가 지면 닫습니다. 들어가실 분은 지금 줄을 서 주세요." --voice male --direction "A town gate guard in his forties, plain mid-low voice. Calling to travellers a few steps away, matter-of-fact, a little weary." --takes 3 --submit-only
comfy-bridge fetch JOB_ID --out .work/local-speech
```

Read `data.info.takes`, [listen](review-integration.md#listening), and take one. Someone who speaks more than one line needs a saved voice.

## A voice for a recurring character

[Who chooses](elevenlabs-voices.md#who-chooses) and [choosing a voice](review-integration.md#choosing-a-voice) apply as with ElevenLabs. When the user chooses, `comfy-bridge gallery --root .work/local-speech` opens a page on this computer that plays each take by its seed. It must keep running after your answer, like the [candidate page](elevenlabs-voices.md#who-chooses).

1. **Neutral.** One ordinary line, `--takes 5`, with a direction that describes the person: age, pitch, texture, pace, manner. Among the clean takes that fit the role choose the liveliest: the manner of this take passes into every later line, and so do noise and room echo. A take that fitted its role perfectly but sounded even gave flat lines, and casting that character again from a livelier one raised her acting from 7.0 to 8.2 of 10 (local takes only). If all takes have echo, add “no reverb, no echo” and cast again; one of six characters needed that.
2. **Strong and soft.** Two separate jobs, a loud line and a quiet one, `--takes 3`, both with the chosen neutral WAV as `--reference` and its exact words as `--reference-text`. Put `[shouts]` before the words of the loud one. Choose one of each: the same person, the right words, a clean end.
3. **Save** in the order neutral, strong, soft. Together 8–13 seconds are best; 15 is the limit, so keep the three lines short. The command refuses takes with the warning `short_for_text` or `near_silent`.

   ```sh
   comfy-bridge voice create .assets/local-voices/guard-v1 --from-takes .work/local-speech/NEUTRAL_ID/take-02.wav .work/local-speech/STRONG_ID/take-01.wav .work/local-speech/SOFT_ID/take-03.wav
   ```

4. **Hear one ordinary line** with the saved voice before making the rest.

`voice-show`, `voice-decide` and the candidate page of this runtime do not know local voices. Their only record is the row in the game project's cast list: `comfy_bridge`, the model, the folder, `reference_sha256` from the command's answer, the direction that worked, status, who chose it and why. The folder (`voice.json` and `reference.wav`) is private, stays out of Git and cannot be rebuilt from the description, so back it up with the project.

## A voice from a recording

Use this when the user supplies a recording of a person who agreed to it, and for any dialect: a voice made from a description does not carry one.

```sh
comfy-bridge voice create .assets/local-voices/innkeeper-v1 --reference .work/local-speech/innkeeper.wav --reference-text "THE EXACT WORDS OF THE RECORDING"
```

- 1–15 seconds, one speaker, dry, without music. Best are three short parts in one manner of speaking each: ordinary, loud, soft. Cut longer recordings in the pauses, and drop the words of every part that you cut.
- The recording must itself have the accent and the liveliness you want. Compare it side by side with another speaker of the dialect: a sample that the local model had invented got 8 of 10 among its own kind and 5 beside a better one (8).
- Whispers still lose the accent. Tears turn into loud sobbing with long breaths, so make extra takes and compare the words.

**An ElevenLabs or Gemini voice as the recording:** not on your own, since a character keeps its tool. If the user asks for it, do it and tell them once what the service says. ElevenLabs' [use policy](https://elevenlabs.io/use-policy) (9 October 2026) forbids using output “to develop, train, fine-tune, or improve any AI model or service” and does not mention a reference for speech. Whether that covers it is not settled here, so advise asking ElevenLabs before a release.

## Lines with a saved voice

```sh
comfy-bridge speech "오늘은 장이 일찍 끝났어요. 내일 아침에 다시 오세요." --profile .assets/local-voices/guard-v1 --direction "Turning a late customer away, polite but tired." --takes 3 --submit-only
```

- **Every line gets a direction**, ordinary ones too: who is addressed and in what attitude, in English. Leave `--voice` out, since the saved voice already decides that.
- **Shouts, whispers and tears need both** a scene (to whom, across what, out of breath) and a tag before the words: `[shouts]`, `[whispers]`, `[crying]`. With six characters, one take each, the tag raised whispers from 5.5 to 8.2, tears from 5.8 to 7.8 and shouts from 7.5 to 8.0. These figures compare local takes only and are higher than those above.
- **A real whisper carries little of the voice**, so it sounds less like the character; that alone is no reason to reject it.
- **Dialect:** write the line in dialect and use a voice made from [a recording that speaks it](#a-voice-from-a-recording). The wording of the direction made no clear difference. Without such a recording, cast with an English description, for example “native speaker of the Gyeongsang dialect from Busan with its strong pitch accent” (a Korean one gave almost no accent), and tell the user that the accent will be faint.
- **Takes** cost only time, about 4 seconds each, but every one has to be heard. Three are enough; deliver [one of those that pass](review-integration.md#choosing-among-takes).
- Always use the saved folder, never a generated line as the next reference.

Check each take as in [listening to a spoken line](review-integration.md#listening-to-a-spoken-line), and read its `warnings`. `long_tail` was three seconds of noise after the last word, which `edit` can cut; `short_for_text` means that words are probably missing, `near_silent` that hardly anything can be heard. If the user wants nothing to leave their computers, `hub-audio-understanding` is not an option either, since it sends the sound to an online model; leave the takes unreviewed and let the user listen.

## Into the library

```json
{
  "name": "gate_guard_closing", "kind": "dialogue",
  "source": ".work/local-speech/JOB_ID/take-01.wav",
  "provider": "comfy_bridge", "model": "zonos3-small-q4_0", "transport": "local",
  "request_id": "JOB_ID",
  "prompt": "성문은 해가 지면 닫습니다. 들어가실 분은 지금 줄을 서 주세요.",
  "notes": "take 1, seed 42, voice: guard-v1 or none, direction: the exact text sent",
  "purpose": "town gate at dusk", "playback": {"intent": "once", "spatial": "3d"}
}
```

`import` keeps the original, writes `master.wav` and `master.ogg`, and makes editing, density finishing and `review` available as for any other line. `generate` has no local provider.

## Rights

The [model card](https://huggingface.co/Zyphra/ZONOS3-Small) puts the weights under Apache 2.0 (checked 2026-12-31). Check it again before a release.
