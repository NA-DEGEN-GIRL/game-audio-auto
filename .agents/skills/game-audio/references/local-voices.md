# Voices with the local model

ZONOS3-Small speaks Korean and English on the operator's own GPU server, through the [`comfy-bridge`](https://github.com/NA-DEGEN-GIRL/comfy-bridge) command. It costs no credits and needs no key. This runtime neither contains the model nor calls it: the bridge makes the takes, you choose, and [`import`](#into-the-library) brings the chosen one into the library.

Use it when the user asks for it (“로컬로”, “로컬 음성으로”), when the character already has a local voice, or when the choice is yours and the part suits it. If nothing was said about tools, speech stays with [ElevenLabs v4](elevenlabs-voices.md).

| Suits | Does not suit |
| --- | --- |
| Passers-by, guards, shopkeepers, crowd replies, system and guide lines, drafts, many plain lines | Leads and key scenes |
| Standard Korean, plain English | Dialects, other accents, children: see [the fixed words](#what-the-bridge-adds) |
| Calm to moderately strong lines | Whispers, tears and screams that carry a scene |

A named tool is binding: if the user wants a lead or a dialect in the local voice, make it, and say in one line what is likely to be weaker.

By ear the owner of this skill found it good for everything except leads and dialect. In a blind test on 2026-12-31 one audio-capable model rated the same 36 Korean lines of six characters, one take each, out of 10:

| | Local | ElevenLabs v4 |
| --- | --- | --- |
| Acting: ordinary, laugh, shout | 5.7, 6.2, 5.8 | 8.0, 9.7, 9.7 |
| Acting: whisper, tears | 5.3, 5.2 | 7.5, 8.0 |
| Naturalness, all lines | 6.7 | 8.7 |
| Breaths, pauses and noise that disturb (lower is better) | 0.7 | 1.9 |

The words were clear and the voice held: all 72 takes were nearest to their own character. The weakness is acting that stays close to ordinary speech.

## Before the first line

`comfy-bridge version` must show 1.16.0 or later, and `comfy-bridge capabilities` must list `speech`. If the command is missing or the server cannot be reached, name that as the blocker. Do not install a model here and do not switch to another tool. Run the commands on the computer that holds this runtime, from its root, so that `import` finds the files.

The bridge owns models, GPU choice and recovery; follow its own guide when it differs from this page.

- **One submission per line.** `--submit-only` prints the job ID; note it, then `fetch` it. After an interruption use `status ID` or `fetch ID`; `recent` lists earlier IDs. Never send the same line again because an answer was lost.
- **Limits.** One speaker, 1–300 characters of text including tags, up to 500 characters of direction. Write numbers and abbreviations as they are spoken. Split long speeches at natural pauses.
- **Keep the fetched folders.** Saving a voice needs each WAV beside its `receipt.json`.

### What the bridge adds

It wraps every direction in fixed words; `info.sampling.instruction` in the receipt shows the result:

```text
A single adult speaking native Seoul Korean. YOUR DIRECTION Clean, dry studio dialogue. One voice only, no music or sound effects.
```

`--voice female` and `male` change the start to “An adult woman” and “An adult man”. So a dialect, an accent or a child in your direction contradicts the first sentence. Seen with bridge 1.16.0: a Busan innkeeper got 2.8 of 10 for her dialect, against 8.8 with v4. How much of that is the model's own limit is unknown. End your direction with a period, or it runs into the next sentence.

## A line for a passer-by

Describe the speaker and the moment together. Without a reference every take may be a different person.

```sh
comfy-bridge speech "성문은 해가 지면 닫습니다. 들어가실 분은 지금 줄을 서 주세요." --voice male --direction "A town gate guard in his forties, plain mid-low voice. Calling to travellers a few steps away, matter-of-fact, a little weary." --takes 3 --submit-only
comfy-bridge fetch JOB_ID --out .work/local-speech
```

Read `data.info.takes`, listen, and take one. Someone who speaks more than one line needs a saved voice.

## A voice for a recurring character

[Who chooses](elevenlabs-voices.md#who-chooses) and [choosing a voice](review-integration.md#choosing-a-voice) apply as with ElevenLabs. When the user chooses, `comfy-bridge gallery --root .work/local-speech` opens a page on this computer that plays each take by its seed. It must keep running after your answer, like the [candidate page](elevenlabs-voices.md#who-chooses).

1. **Neutral.** One ordinary line, `--takes 5`, with a direction that describes the person: age, pitch, texture, pace, manner. Choose a clean take: noise or room echo in it would pass into every later line. If all takes have echo, add “no reverb, no echo” and cast again; one of six characters needed that.
2. **Strong and soft.** Two separate jobs, a loud line and a quiet one, `--takes 3`, both with the chosen neutral WAV as `--reference` and its exact words as `--reference-text`. Choose one of each: the same person, the right words, a clean end.
3. **Save** in the order neutral, strong, soft. Together 8–13 seconds are best; 15 is the limit.

   ```sh
   comfy-bridge voice create .assets/local-voices/guard-v1 --from-takes .work/local-speech/NEUTRAL_ID/take-02.wav .work/local-speech/STRONG_ID/take-01.wav .work/local-speech/SOFT_ID/take-03.wav
   ```

4. **Hear one ordinary line** with the saved voice before making the rest.

`voice-show`, `voice-decide` and the candidate page of this runtime do not know local voices. Their only record is the row in the game project's cast list: `comfy_bridge`, the model, the folder, `reference_sha256` from the command's answer, the direction that worked, status, who chose it and why. The folder (`voice.json` and `reference.wav`) is private, stays out of Git and cannot be rebuilt from the description, so back it up with the project.

A supplied recording may be used only with the speaker's permission, together with its exact words. Do not copy a character's ElevenLabs or Gemini voice into the local model on your own: a character keeps its tool, and that service's terms would have to allow it.

## Lines with a saved voice

```sh
comfy-bridge speech "오늘은 장이 일찍 끝났어요. 내일 아침에 다시 오세요." --profile .assets/local-voices/guard-v1 --direction "Turning a late customer away, polite but tired." --takes 3 --submit-only
```

- **Every line gets a direction**, ordinary ones too: who is addressed and in what attitude, in English. In the test it raised ordinary lines from 3.7 to 4.5 of 10.
- **Shouts:** describe the scene more fully (to whom, across what, out of breath) and put `[shouts]` before the words. With three characters, one take each, both together got 8.0, the scene alone 7.3, a few words 6.3.
- **Whispers and tears:** the same with `[whispers]` and `[crying]` helped some characters and harmed others. If two different directions fail, say so instead of making more takes.
- **Takes** cost only time, about 4 seconds each, but every one has to be heard. Three are enough; deliver one.
- Always use the saved folder, never a generated line as the next reference.

Check each take as in [listening to a spoken line](review-integration.md#listening-to-a-spoken-line), and read its `warnings`: `long_tail` was three seconds of noise after the last word, which `edit` can cut. If the user wants nothing to leave their computers, `hub-audio-understanding` is not an option either, since it sends the sound to an online model; leave the takes unreviewed and let the user listen.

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
