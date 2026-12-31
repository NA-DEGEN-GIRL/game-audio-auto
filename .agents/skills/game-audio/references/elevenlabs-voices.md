# Voices with ElevenLabs v4

Default for every spoken line, characters and narration alike, since **2026-12-29**: `eleven_v4`, selected by `provider: "auto"`. An accepted character keeps its own provider, model and voice. A missing key is a blocker to report, not a reason to switch to [Gemini](gemini-voices.md) or the [local model](local-voices.md). Access, keys and the plugin are in [providers.md](providers.md).

Work in this order: choose the voice, settle the tone, write the line, then make takes and listen. A wrong voice or a wrong tone is not repaired by more takes.

## Choose the voice

| Situation | Use |
| --- | --- |
| The character already has an accepted voice | That voice, unchanged |
| A named or recurring character, or a cast that must be told apart | [Design](#design-a-voice) one voice per character |
| A passer-by, a narrator, a quick draft | A native speaker from the [library](#find-a-voice-in-the-library) |
| An accepted character should become older, rougher, brighter | [Remix](#remix-a-voice); the original stays as it is |

A calm narrator does not become a convincing scream through directions, so choose or design a voice for the loudest thing the character has to do. Take a speaker whose own language is the language of the line; the voices already in an account may all be English.

For a cast, make the voices differ in age, pitch, texture and pace, not only in name, and compare one short line from each side by side.

### Who chooses

A voice that is accepted or on [trial](#record-the-choice), or that the user named, is used without asking. For a new one the first row that fits applies:

| Situation | Do |
| --- | --- |
| The user wants to choose, or nobody here can listen | Show the candidates, with your recommendation if they were heard, and wait |
| The user leaves it to you (“알아서 해줘”) | Choose, store, make the lines, and say which voice you took and why |
| Nothing said, and the character is a lead, will return, or gets five or more lines now | Ask once for all such characters together, with candidates and a recommendation, and wait |
| Nothing said, a smaller part | Choose, store, make the lines, and show the other candidates too, so that the user can still change it |

Waiting means neither `voice-keep` nor lines for that character; other work goes on. To show candidates, run this from the runtime root in the background and give the user the address it prints. It must keep running after your answer: many agent tools end the processes they started when the turn ends, so start it apart from the session or as a background task that outlasts the turn.

```sh
uv run --no-sync python scripts/voice_candidates.py smith-a-v1 smith-b-v1 witch-v1
```

The page plays the previews at matched loudness and labels them A1, A2, B1 and so on; the user names a label in the chat, and the script's output says which file it is. Requests with the same `display_name` appear as one character. Stop the script once the user has answered or moved on. The address works only on the computer that runs the script; for a user elsewhere, deliver the preview files that `voice-show` lists. Library voices have links instead.

### Record the choice

```sh
uv run --no-sync python -m game_audio.cli voice-decide smith-a-v1 --status accepted --by user --reason "Dry and heavy, still clear when he shouts"
```

- `accepted`: the user picked or approved it, or left the choice to you. `--by user` only for what the user decided.
- `trial`: nobody said who chooses, you did, and the user has not reacted yet. It becomes `accepted --by user` when they approve it, or hear it and order more lines with it.
- `rejected`: stored but no longer used. It still occupies a voice slot; name it to the user and delete nothing yourself.

`voice-show` prints the decision as `choice`; `undecided` means that nobody recorded one, not that the voice was refused. The game project's cast list says which voice a character has now. Keep one row per character: provider, model, `voice_id`, `stability`, the direction that worked, status, who chose it and why, and the reference file. Library voices, Gemini's prebuilt ones and [voices of the local model](local-voices.md#a-voice-for-a-recurring-character) have no record in this runtime, so `voice-decide` does not know them: their row is the only record and also needs the source and any notice period.

**The reference for later lines** is the kept preview, Gemini's sample or the library's preview. Compare the first line with it, since another model may have made it. Once a calm, dry line is accepted, use that line; a whisper or a shout is no reference.

**What to expect from a stored voice.** On 2026-12-30 six designed voices spoke 36 new lines, two takes each. Two speaker-recognition models placed all 72 takes nearest to their own character. Ordinary lines were closest to the preview, shouts and tears furthest, as with real actors; so a strong line may differ, as long as it is still the same person. The other way round, a voice whose preview is mostly fear or joy can sound older or calmer in ordinary lines. Hear one ordinary line before you accept it.

### Find a voice in the library

```sh
uv run --no-sync python -m game_audio.cli library-voices --locale ko-KR --gender male --age old --min-notice-days 365
```

The command returns only voices whose library entry names this locale as their own, not foreign voices that merely support the language. Listening confirms the accent. `--age` takes `young`, `middle_aged` or `old`; there is no label for children, so listen before promising a child's voice. Other filters are `--use-case`, `--search` and `--sort`. When `next_page` is not null, pass it as `--page`. Listen to `preview_url` before choosing. Use the `voice_id` directly, without adding the voice to the account.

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
2. `preview_text` (100–1000 characters) is what the candidates say. Write it in the character's language and manner, with an ordinary line, the loudest moment the role needs and the quietest; a voice that sounds right only when calm shows here. With ElevenLabs the tone of this text does not carry over ([with Gemini it does](gemini-voices.md#the-sample-decides-how-every-line-sounds)): in a test on 2026-12-30 three voices re-recorded with calm, mixed or only shouted text spoke the same new lines alike. So write it for judging the voice.
3. `voice-create` returns three previews and stores nothing in the account. It costs the preview text once, about one credit per character, so stay near the minimum length.
4. For a lead, make two requests that really differ, for example in age, pitch or manner, and a third only if the user wants more choice; one is enough for a smaller part. Give them the same `display_name` and `preview_text`, so that only the voice differs. Add up the previews of the whole cast first and keep to the user's limit.
5. Listen as in [choosing a voice](review-integration.md#choosing-a-voice) and settle [who chooses](#who-chooses). `voice-keep` then stores one preview in the account and uses one of its voice slots; `account` shows them.

To store another preview of the same design, because the user changed their mind or it suits another character, give it its own name:

```sh
uv run --no-sync python -m game_audio.cli voice-keep smith-v1 --preview 1 --as smith-v2
```

This costs no new previews, but one more slot; the first voice stays. ElevenLabs does not say how long previews can still be stored; it worked minutes after the design, later is untested. Only if it reports the preview itself as gone does the voice need a new design; after any other refusal, fix the cause and run the same command again. After a change of voice, mark the old one `rejected` and tell the user which finished lines still have it.

`voice-show NAME` reads the saved record, the preview paths and the `voice_id`. Its `design_model` is not the model for lines; that stays `eleven_v4`. A changed design needs a new `name`. No expiry is documented for stored voices.

Creating and keeping are sent once and never retried automatically, HTTP 500 included. After an interruption run `voice-show NAME`, with `--as` the new name, and follow its `unresolved` advice.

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

`prompt` holds only the change, one per remix, in at least 20 characters. `prompt_strength` runs from 0 (subtle) to 1 (strong); without it the service uses 0.6. One request is enough, also for a lead; the other steps are the same as for a design, and the result is a new voice with its own ID. It works for voices you designed or cloned, and for library voices with an infinite notice period. A remix is a new identity: compare it with the original before replacing an accepted character. The emotion of one line belongs in a tag, not in a remix.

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

- **Every line gets a direction, an ordinary one too.** Work out who is addressed and why, then write only the attitude, in two to four words: `[gruff but fond]`, `[earnest, slightly worried]`. “Calm” or “neutral” says nothing. In a test on 2026-12-31 with 12 ordinary lines, two takes each, directions that described the scene in eight to ten words made two takes say a sentence twice, and “rattling off the prices” put a rattling noise before a line. The short ones had no such fault and sounded the same in 8 lines, worse in 2. v4 takes much of the tone from the words themselves, so a direction changes an ordinary line only a little; if it still sounds read aloud, say more plainly what the voice does.
- **Directions are `[tags]` inside `prompt`**, in English also for Korean lines, placed before the words they apply to. Anything outside brackets is spoken. `instruction` and `<tags>` belong to Gemini and are rejected.
- **Say what the voice does**, not only the emotion: `[low, gravelly voice]`, `[whispering through clenched teeth]`, `[sighs]`, `[out of breath]`. Two or three qualities may share one tag.
- **Avoid words with a second meaning as a sound.** They can be taken literally: `[barking a warning]` put a dog's bark before the line in two of three design previews. Write `[shouting a warning]`.
- **Write a laugh that must be heard into the line as well**, after its tag: `[low chuckle] 크흐흐.`, `[laughs heartily] 하하하!`. In a test on 2026-12-30 with two characters, the tag alone gave no laugh in 4 takes, and with the sound written out all 5 had one.
- **Punctuation is direction too.** A comma lets two sentences run together, a full stop or `!` separates them, `…` adds a pause and weight. SSML such as `<break>` is not supported.
- **Write numbers, symbols and abbreviations as they are spoken.** Respell a name that is misread.
- **`stability`** and **`similarity`** (0–1, optional) are the only voice settings of v4; the service uses 0.5 and 0.75. Leave both out at first. ElevenLabs describes low stability as more emotional and less predictable, high as steadier and flatter; for strong emotion 0–0.3 is worth a comparison by ear. With three voices on 2026-12-30, stability 0.2 or 0.9 and similarity 1.0 made no clear difference to measured likeness or pitch; the acting was not judged. Stability 0.2 did not produce a whisper, changing the tag did. v4 has no speed or style setting: write `[speaking quickly]`.
- **Pace.** Use a natural conversational pace unless the scene asks for less. A threatening character need not speak slowly.
- **Length.** Omit `duration_seconds`; delivery decides it. A request in this runtime holds up to 5,000 characters and one speaker. Make one file per line.

## Strong emotion and shouting

This applies to both speech tools; only the notation differs (`[tag]` here, `instruction` and `<tag>` for [Gemini](gemini-voices.md#shouting-with-gemini)).

A line can be loud, clear and well voiced and still be wrong for the scene. Settle the tone first: who hears the line, how far away they are, and what the speaker is doing at that instant — blurting it out, giving an order, begging, threatening. Write that action as one short phrase, such as `[sudden shock, yelling in one breath] 뒤로 물러나, 다리가 무너진다!`. Emotion words alone (`desperate`, `terrified`) invite a performance of fear.

Plan **three takes in total** for such a line and deliver one. If the tone is clear, use `variants: 3`; if the scene really allows two or three, divide the three takes among them. Shouting costs pronunciation, so check the feeling and every word of every take as described in [listening to a spoken line](review-integration.md#listening-to-a-spoken-line), then take one as in [choosing among takes](review-integration.md#choosing-among-takes) and say that it came from three. If nobody can listen, deliver all three as unreviewed and let the user choose. “하나만” limits what is delivered; a limit on takes or credits limits the takes. If no take fits, change the direction before spending more, and report it. Never change an accepted character's voice on your own. Add reverb and other effects later, as a separate edit.

Observed on 2026-12-29 with “뒤로 물러나! 다리가 무너진다!” and “Get back! The bridge is collapsing!”. An audio-capable model rated how well each take fits the scene, out of 10, without knowing its source. Each tool used its own four voices for all tones, with 8 v4 and 10 Gemini takes per tone:

| Tone in the direction | ElevenLabs v4 | Gemini |
| --- | --- | --- |
| Blurting out in sudden shock, one breath (comma between the sentences) | 9.3 | 8.6 |
| Barking a sudden order | 4.4 | 7.3 |
| Screaming to a friend far away, begging | 5.4 | 3.9 |

In this test the tone moved the score more than the tool did. This is one scene with few takes, the comma changed together with the first tone, and scores for the same file moved by up to 4 points between sessions. Take the method from it, not the phrase. In a separate test both shouted takes of the smith broke the start of 쇳물이; of the two calm takes one was clean and one had a slight slip.

## Whispers and tears

Both can come back as ordinary speech, clean and in the right voice, so check them by ear. In the test with six stored voices this happened to two characters each. Changing the direction repaired all four. The scores are out of 10, from an audio-capable model that did not know the direction. For whispers there is one number per character, one take each; for tears it is the range over two characters with two takes each:

| Direction | Score |
| --- | --- |
| `[whispering, wary]`, `[whispering, cautious]` | 1, 1: a low speaking voice |
| `[whispers]` | 8, 6 |
| `[barely audible whisper, only breath, no voice]` | 9, 8 |
| One tag before the line: `[quiet, voice trembling, holding back tears]`, `[crying quietly, voice trembling]` | 3–5: composed |
| `[crying, voice breaking]` before the line | 8 |
| Tags where the crying changes, as below | 9–10 |

- **Whisper.** Describe only the breath. If the voice still sounds, remove the mood word before you try anything else.
- **Tears.** Place short tags where the breath catches and where the voice fails: `[voice breaking] 제가 조금만 더 빨랐으면 살릴 수 있었어요. [shaky breath] 저한테 고맙다고 했는데, [crying, barely able to speak] 저는 아무것도 못 했어요.` `[sobbing, struggling to speak through tears]` added harsh gasps.

The other four characters whispered or cried well with one simple tag, so begin with that and use these when it fails.

## Takes, cost and recovery

- **A misread word** differs from take to take, so first choose another take. If you make a new one, give the request another `seed`: its takes use `seed`, `seed` + 1 and so on, and without the field every request starts at 42 again. On 2026-12-30 a broken word came back when the same line was sent again with seed 42, and was clean with 43. Only when takes with different seeds all misread it, respell or reword it; ask first if the words are the user's. Do not collect a list of difficult words from single takes.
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

Use Gemini when the user names it, when the character already has a Gemini voice, or when the choice is yours and price matters, for example for thousands of plain lines. On 2026-12-29 the list prices were about $0.08 per minute of speech for [v4](https://elevenlabs.io/pricing/api) and $0.0135 for [Gemini 3.8 Flash TTS](gemini-voices.md#setup), whose price doubles in 2027. Say so in one line. Published listening tests favour different tools in different languages, and none of those found on 2026-12-29 compared the two in Korean, so do not claim that either is generally better. In our own test on 2026-12-31 both spoke the same 36 Korean lines with six designed characters, rated blind by one audio-capable model, one take per line, out of 10:

| | v4 | Gemini |
| --- | --- | --- |
| Acting, all lines | 8.5 | 8.4 |
| Ordinary lines | 8.0 | 7.8 |
| Laughs, shouts | 9.7, 9.7 | 8.0, 7.8 |
| Whispers, tears | 7.5, 8.0 | 9.2, 9.8 |
| Busan dialect, one character | 8.8 | 5.5 |

Gemini breathes more audibly and speaks more slowly. These figures need its [two rules](gemini-voices.md#the-sample-decides-how-every-line-sounds): in a first round with long descriptions and undirected ordinary lines, those lines got 6.5. Do not mix tools within one character. For minor parts without credits there is also the [local model](local-voices.md).

Sources, checked 2026-12-29 and 2026-12-30: [prompting v4](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices), [speech guide](https://elevenlabs.io/docs/eleven-creative/playground/text-to-speech), [Voice Design](https://elevenlabs.io/docs/api-reference/text-to-voice/design), [remix](https://elevenlabs.io/docs/api-reference/text-to-voice/remix), [library](https://elevenlabs.io/docs/api-reference/voices/voice-library/get-shared).
