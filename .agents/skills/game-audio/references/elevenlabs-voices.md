# Voices with ElevenLabs v4

Default for every spoken line, characters and narration alike, since **2026-12-29**: `eleven_v4`, selected by `provider: "auto"`. An accepted character keeps its own provider, model and voice. A missing key is a blocker to report, not a reason to switch to [Gemini](gemini-voices.md). Access, keys and the plugin are in [providers.md](providers.md).

Work in this order: choose the voice, settle the tone, write the line, then make takes and listen. A wrong voice or a wrong tone is not repaired by more takes.

## Choose the voice

| Situation | Use |
| --- | --- |
| The character already has an accepted voice | That voice, unchanged |
| A named or recurring character, or a cast that must be told apart | [Design](#design-a-voice) one voice per character |
| A passer-by, a narrator, a quick draft | A native speaker from the [library](#find-a-voice-in-the-library) |
| An accepted character should become older, rougher, brighter | [Remix](#remix-a-voice); the original stays as it is |

ElevenLabs calls the voice the choice with the largest effect. A calm narrator does not become a convincing scream through directions, so choose or design a voice for the loudest thing the character has to do. Take a speaker whose own language is the language of the line; the voices already in an account may all be English.

For a cast, make the voices differ in age, pitch, texture and pace, not only in name, and compare one short line from each side by side. Write the choice down in the game project, one row per character: provider, model, `voice_id`, `stability`, and the direction that worked.

### Find a voice in the library

```sh
uv run --no-sync python -m game_audio.cli library-voices --locale ko-KR --gender male --age old --min-notice-days 365
```

The command returns only voices whose library entry names this locale as their own, not foreign voices that merely support the language. Listening confirms the accent. `--age` takes `young`, `middle_aged` or `old`; there is no label for children, so listen before promising a child's voice. Other filters are `--use-case`, `--search` and `--sort`. When `next_page` is not null, pass it as `--page`. Listen to `preview_url` before choosing; if nobody can listen, show the user a few candidates with their links. Use the `voice_id` directly, without adding the voice to the account.

- **Notice period.** The owner of a library voice can withdraw it. `notice_period` is how many days it then stays usable; without one it can disappear at once. For anything that will be recorded again later, ask for a long period or design a voice.
- **Rate.** `rate` above 1 costs that many times more. Such voices appear only with `--custom-rates`. The plan does not know the rate, so do not use one under a credit limit.
- **Not exclusive.** Anyone else can use the same voice.
- **Labels are sparse.** On 2026-12-29 the library held 723 voices with the locale `ko-KR`, only 12 of them labelled `characters_animation`. Search by age, gender and description as well.

### Design a voice

```json
{
  "provider": "elevenlabs",
  "name": "smith-v1",
  "display_name": "늙은 대장장이",
  "prompt": "A Korean man in his late sixties, a village blacksmith. Native standard Korean. Low, gravelly, weathered voice with a dry rasp, blunt and unhurried in ordinary speech, able to shout loudly over a forge. Clean studio recording.",
  "preview_text": "어서 오게. 이 검은 삼십 년 동안 한 번도 부러진 적이 없어. [low chuckle] 자네 손에서 부러지면, 그건 검이 아니라 자네 탓이지. [shouting a warning] 거기서 떨어져! 쇳물이 튄다! [quiet, tired] 이 늙은이보다 먼저 죽지는 말게."
}
```

```sh
uv run --no-sync python -m game_audio.cli voice-plan .work/voice-smith.json
uv run --no-sync python -m game_audio.cli voice-create .work/voice-smith.json
uv run --no-sync python -m game_audio.cli voice-keep smith-v1 --preview 3
```

1. Always write `provider`; a voice request has no default. `name` is lowercase letters, digits, `-` and `_`. `prompt` (20–1000 characters) describes what stays the same in every line: age, gender, native language and accent, pitch, texture, pace, manner, and “clean studio recording”. Do not imitate a named real person.
2. `preview_text` (100–1000 characters) is what the candidates say. Write it in the character's language and manner, with an ordinary line, the loudest moment and a quiet one; a voice that sounds right only when calm shows here.
3. `voice-create` returns three previews and stores nothing in the account. It costs the preview text once, about one credit per character, so stay near the minimum length.
4. Listen to all three. If neither you nor a [listening tool](review-integration.md) can hear them, give the user the three files and wait: the chosen voice shapes every later line. `voice-keep` then stores one in the account and uses one of its voice slots; `account` shows them.

`voice-show NAME` reads the saved record, the preview paths and the `voice_id`. Its `design_model` is not the model for lines; that stays `eleven_v4`. A changed design needs a new `name`. No expiry is documented for stored voices.

Creating and keeping are sent once and never retried automatically, HTTP 500 included. After an interruption run `voice-show NAME` and follow its `unresolved` advice. An unclear `voice-keep` is settled by running it again: it first looks for the voice in the account. Unclear previews cannot be fetched again and may have been billed, so ask the user before starting over under a new name.

A test on 2026-12-29 with nearly the same request: an audio-capable model heard all three previews as native Korean and rated their fit 7, 8 and 9 out of 10, so the choice matters. The kept voice was still recognised as the same man in later calm and shouted lines.

### Remix a voice

```json
{
  "provider": "elevenlabs",
  "name": "smith-older-v1",
  "display_name": "더 늙은 대장장이",
  "base_voice": "REPLACE_WITH_VOICE_ID",
  "prompt": "Ten years older, with a thinner and shakier voice.",
  "prompt_strength": 0.6,
  "preview_text": "자네 왔는가. 이제는 망치 드는 것도 예전 같지 않아. [sighs] 그래도 이 검만은 내 손으로 끝내고 싶네. [shouting a warning] 물러서게! 불똥이 튄다! [quiet, tired] 젊을 때는 이런 건 일도 아니었는데 말이야."
}
```

`prompt` holds only the change, one per remix, in at least 20 characters. `prompt_strength` runs from 0 (subtle) to 1 (strong); without it the service uses 0.6. The steps are the same as for a design, and the result is a new voice with its own ID. It works for voices you designed or cloned, and for library voices with an infinite notice period. A remix is a new identity: compare it with the original before replacing an accepted character. The emotion of one line belongs in a tag, not in a remix.

## Write the line

```json
{
  "name": "smith-warning",
  "kind": "dialogue",
  "dialogue_role": "character",
  "provider": "elevenlabs",
  "model": "eleven_v4",
  "voice_id": "REPLACE_WITH_VOICE_ID",
  "language": "ko",
  "prompt": "[shouting an urgent warning] 거기서 떨어져! 쇳물이 튄다!",
  "variants": 3,
  "purpose": "warning in the forge scene",
  "acceptance": ["every word clear", "urgent and loud", "recognisably the smith"],
  "playback": {"intent": "once", "spatial": "3d"},
  "export": {"sample_rate": 48000, "channels": "mono", "subtype": "PCM_24"}
}
```

```sh
uv run --no-sync python -m game_audio.cli plan .work/smith-warning.json
uv run --no-sync python -m game_audio.cli generate .work/smith-warning.json --async
uv run --no-sync python -m game_audio.cli job JOB_ID
```

Name provider and model for a character, so that a later change of default does not touch it. `language` is a code without region (`ko`, `en`) and defaults to `ko`. If no script was given, write short lines that fit the character and show them with the result.

- **Directions are `[tags]` inside `prompt`**, in English also for Korean lines, placed before the words they apply to. Anything outside brackets is spoken. `instruction` and `<tags>` belong to Gemini and are rejected.
- **Say what the voice does**, not only the emotion: `[low, gravelly voice]`, `[whispering through clenched teeth]`, `[sighs]`, `[out of breath]`. Two or three qualities may share one tag.
- **Avoid words with a second meaning as a sound.** They can be taken literally: `[barking a warning]` put a dog's bark before the line in two of three design previews. Write `[shouting a warning]`.
- **Punctuation is direction too.** A comma lets two sentences run together, a full stop or `!` separates them, `…` adds a pause and weight. SSML such as `<break>` is not supported.
- **Write numbers, symbols and abbreviations as they are spoken.** Respell a name that is misread.
- **`stability`** (0–1, optional) is the only voice setting the runtime sends. The service's usual value is 0.5. Try 0–0.3 for strong emotion, at the price of more variation between takes; high values sound flat. v4 has no speed or style setting: write `[speaking quickly]`.
- **Pace.** Use a natural conversational pace unless the scene asks for less. A threatening character need not speak slowly.
- **Length.** Omit `duration_seconds`; delivery decides it. A request in this runtime holds up to 5,000 characters and one speaker. Make one file per line.

## Strong emotion and shouting

This applies to both speech tools; only the notation differs (`[tag]` here, `instruction` and `<tag>` for [Gemini](gemini-voices.md#shouting-with-gemini)).

A line can be loud, clear and well voiced and still be wrong for the scene. Settle the tone first: who hears the line, how far away they are, and what the speaker is doing at that instant — blurting it out, giving an order, begging, threatening. Write that action as one short phrase, such as `[sudden shock, yelling in one breath] 뒤로 물러나, 다리가 무너진다!`. Emotion words alone (`desperate`, `terrified`) invite a performance of fear.

Plan **three takes in total** for such a line and deliver one. If the tone is clear, use `variants: 3`; if the scene really allows two or three, divide the three takes among them. Shouting costs pronunciation, so check the tone and every word of every take, and say that the delivered one was chosen from three. If nobody can listen, deliver all three as unreviewed and let the user choose. “하나만” limits what is delivered; a limit on takes or credits limits the takes. If no take fits, change the direction before spending more, and report it. Never change an accepted character's voice on your own. Add reverb and other effects later, as a separate edit.

Observed on 2026-12-29 with “뒤로 물러나! 다리가 무너진다!” and “Get back! The bridge is collapsing!”. An audio-capable model rated how well each take fits the scene, out of 10, without knowing its source. Each tool used its own four voices for all tones, with 8 v4 and 10 Gemini takes per tone:

| Tone in the direction | ElevenLabs v4 | Gemini |
| --- | --- | --- |
| Blurting out in sudden shock, one breath (comma between the sentences) | 9.3 | 8.6 |
| Barking a sudden order | 4.4 | 7.3 |
| Screaming to a friend far away, begging | 5.4 | 3.9 |

In this test the tone moved the score more than the tool did. This is one scene with few takes, the comma changed together with the first tone, and scores for the same file moved by up to 4 points between sessions. Take the method from it, not the phrase. In a separate test both shouted takes of the smith broke the start of 쇳물이; of the two calm takes one was clean and one had a slight slip.

## Takes, cost and recovery

- Calm lines need one take, key emotional ones three in total, as described above.
- **Cost.** Directions are billed like spoken text. In our account v3 and v4 lines cost about 0.28 credits per character of `prompt` on 2026-12-29, so a take with 98 characters cost 27; a design costs a full credit per character of `preview_text`. The plan counts one credit per character as an upper estimate. `remote.json` keeps the billed amount as `character-cost`, and `account` shows the balance, with a delay. For a user's limit set `max_credits`; it is compared with the estimate including retries, per request. A design has no such field, so subtract its cost from the limit first.
- **Turbo.** `eleven_v4_turbo` costs half and is made for low latency. Use it when the user asks for it or for drafts, not for a character accepted on v4.
- **Recovery.** A failed or interrupted line is continued with `resume JOB_ID`, never by a new request; see [retries and recovery](retries.md).
- **Finishing.** `dialogue_processing: "auto"` leaves ElevenLabs audio unprocessed. `density` is available on request.
- **Model changes.** A new model may change how a voice sounds. Keep accepted characters on the model they were accepted with, and compare before moving them.

## v3 and v4 in Korean

The shouted line “뒤로 물러나! 다리가 무너진다!”, rated on 2026-12-29 by an audio-capable model that did not know the source:

| Model | Takes | Urgency | Naturalness | Words |
| --- | --- | --- | --- | --- |
| `eleven_v3`, four native Korean voices | 10 | 3–9 | 4–7 | 뒤로 misheard in 8 |
| `eleven_v4`, the same four voices | 8 | 8–10 | 8–9 | Clear in all 8 |

This is one line and no human listener. v4 is not free of errors in shouting: one of four later takes had a false start, and both shouted smith takes broke a word. Use `eleven_v3` only when the user names it or a character was accepted on it.

## When Gemini is the better choice

Use Gemini when the user names it, when the character already has a Gemini voice, or when the choice is yours and price matters, for example for thousands of plain lines. On 2026-12-29 the list prices were about $0.08 per minute of speech for [v4](https://elevenlabs.io/pricing/api) and $0.0135 for [Gemini 3.8 Flash TTS](gemini-voices.md#setup), whose price doubles in 2027. Say so in one line. Published listening tests favour different tools in different languages, and none of those found on 2026-12-29 compared the two in Korean, so do not claim that either is generally better. In one test of our own, the same blacksmith designed with both and rated blind by an audio-capable model, v4 shouted with far more force, while Gemini spoke more slowly and breathily and sounded at least as natural in calm lines. Do not mix tools within one character.

Sources, checked 2026-12-29: [prompting v4](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices), [speech guide](https://elevenlabs.io/docs/eleven-creative/playground/text-to-speech), [Voice Design](https://elevenlabs.io/docs/api-reference/text-to-voice/design), [remix](https://elevenlabs.io/docs/api-reference/text-to-voice/remix), [library](https://elevenlabs.io/docs/api-reference/voices/voice-library/get-shared).
