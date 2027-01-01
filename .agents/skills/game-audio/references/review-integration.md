# Review and game integration

Use criteria grounded in the requested purpose. Inspect the actual delivered file, not just a provider preview or an earlier revision.

| Evidence | What it establishes | What it does not establish |
| --- | --- | --- |
| Hash/format/duration/peak/RMS/DC analysis | File identity and bounded numerical properties | Naturalness, acting, material identity, musical continuity |
| Actual listening with method and ranges | Audible findings in the reviewed coverage | Unheard takes, untested repetitions or every gameplay mix |
| Repeated preview at intended cadence | Seam/repetition/fatigue in that preview | Runtime randomization, spatial attenuation or concurrency behavior |
| Actual engine import/playback | Observed target integration behavior | Every platform/device or other engine |

The numerical analyzer reports sample peak, per-channel RMS/DC, near-full-scale sample count, the first/last samples above a -50 dBFS inspection threshold and boundary sample difference. It does not implement true-peak/loudness certification, beat detection or a quality score. Threshold crossing is not guaranteed to be the semantically meaningful contact/attack. `audition --target-lufs` uses FFmpeg preview normalization; do not generalize it into final mix approval.

For short-dialogue or postprocessing A/B tests, measure the rendered preview's actual integrated loudness and true peak; a requested `loudnorm` target alone does not establish matched playback. Prefer one constant gain per clip and a shared achievable loudness target, lowering the common target when peak headroom requires it. This avoids adding a second, unlabelled dynamic processor to an EQ/compression comparison. Keep the old preview and source immutable, use new preview paths, and record achieved levels separately from targets. Equal integrated loudness improves comparison control but does not guarantee identical perceived loudness or establish voice quality.

Review each requested take that will be delivered. Inspect onsets/tails for cuts, unwanted extra events, noise or metallic artifacts, perspective, identity consistency and suitability at the intended gain. Repetition review should include relevant spacing and overlap; BGM/ambience loops need three cycles heard in full (`audition --repeat 3`). If the game mixes cues together, evaluate masking at the actual mix level.

## Listening

Every take you deliver is heard first, and so are all candidates before a choice. What counts is a session that really takes in the sound, a listening tool, or a person's report. An opened file, a player shown to the user, a transcript or a spectrum does not count.

A piece cut out of a heard recording, such as one step of a walk, is a new file and is heard on its own: the cut can clip its start or let in the next sound. Put all pieces into one call.

| Situation | Who listens |
| --- | --- |
| This session can hear audio files | You. For a question that must stay blind, such as the first step for speech, use the next row if you already know the script or the brief |
| It cannot | The `hub-audio-understanding` skill, without asking first. It owns the route, file limits, follow-up and recovery; follow it as written. The files and your question go to its provider |
| The sound must fit a picture | `hub-video-understanding`, on a recording with its sound |
| Nothing may leave the machine, `only_local` is set, or no listener is available | The user. Deliver playable previews, leave `listening: unreviewed` and say what remains to be heard |

“로컬로” said about a voice names the generator; it does not rule out the Hub's listener.

**Prepare the call.** Put everything you want to compare into one call: takes, candidates, references. Eighteen short clips in one call each got a usable note. Scores for one file move between calls, so compare only inside one. Shuffle the clips, name them neutrally (`01.wav`, `02.wav`), give each one constant gain so that loudness does not decide, and keep the key. Do not ask again what saved observations already answer; a second call needs a new question. If the listener reports a part as unheard, send only that part again.

The Hub reads only folders it is allowed to, normally the project this session works in and its own exchange folder. Copy the clips into the project's `.work` before the call; files in this runtime's library are refused when the session works elsewhere.

**Ask what suits the sound.** Except for speech one call is usually enough: ask the first column without revealing the brief, then hold the answers against the brief yourself. Do so even though the Hub's skill would pass a known goal on. If the listener names a different source but describes what you wanted, such as a hammer for a chop in the kitchen, one more call that states the purpose may ask whether it reads right there; report both answers.

| Sound | Ask the listener | Compare with the brief |
| --- | --- | --- |
| Effects | What happens, in order; how it starts and ends; weight and distance; sounds that do not belong, with their time | Is every stage there, and does it read as the intended action? |
| Ambience and other loops | What is it, and what else is in it? Is a join audible, when, and what gives it away? Which sounds stand out when it repeats? | Is it the intended source and nothing else? Does it stay in the background at the intended level? |
| Music | Mood and how it develops, unwanted voices, the join | Does it serve the scene? For a song, the sung words against the lyrics |
| Speech | [Its own three steps](#listening-to-a-spoken-line) | |

For a join, `audition loop.wav --repeat 2 --output twice.wav` plays the file twice without a gap; the join lies at the length of the file. Pass the four seconds before and after it as one interval, uncompressed (`transport: "pcm"`), among intervals without a join, and do not say which is which. This settles the join only; what tires when it repeats shows in the full cycles.

Observed on 2026-12-31 with faults built into finished sounds, one blind call each, by the Hub's default listener: of 12 effects it called all 6 intact ones clean and named 5 of 6 faults (two cut tails, a missing attack, a doubled hit, clicks). The sixth was a chest without its creak: it described the gap but could not call it a fault, because only the brief shows that a stage is missing. Of 10 loop excerpts it raised no alarm on the 3 without a join and was certain about a 0.12 s gap, but only suspected the place where 0.31 s of music was missing. Check a weak suspicion about music against the beat yourself, and say so if it stays open.

Do not turn the user's feedback on one take into approval of all variants.

## Saving a review

The `review` command stores `audio_sha256`, statuses, method, listened ranges, evidence, findings and untested criteria in a sidecar; prior review records are preserved. New audio revisions begin unreviewed. Status `pass` cannot be inferred from empty warnings. Source hashes protect provenance, not aesthetic quality.

## Choosing a voice

For the candidates of one character, before any line is made. [Prepare the call](#listening) with all of them. Two separate calls:

1. **Without the description.** Per clip: age, pitch, texture, pace, manner and accent, whether it is one person throughout, and every artifact.
2. **With the role.** What the character is, what they must be able to do, and also a clip of every voice already chosen for the cast. Which candidates fit, which hold up in the loudest and the quietest part, which could be confused with someone else? For a new cast, compare the favourites of all characters with each other at the end.

First rule out: artifacts, a voice that changes into another person, an accent that does not belong to the role, a loud or quiet part it cannot do. Then rank the rest by fit and by distance from the cast. Give the user the reason in words, not a score.

## Listening to a spoken line

For speech from any provider. The questions are the same for a person and for a [listening tool](#listening); several lines fit into one call. First write down for yourself what the line has to do: the feeling, the word where it changes, how strong it is, who hears it and from how far. Then ask in this order, each step in its own call, because a later step gives away the answer to an earlier one. The advice in the Hub's skill that one listen normally suffices does not apply here: these steps are different questions and all of them are requested.

1. **Feeling, without the script.** For every line; an ordinary one has a listener and an attitude too, and reading aloud is a fault. Shuffle the clips and reveal neither script, scene nor intention. Ask for the feeling at the start and at the end, its strength, the word where it changes, who is addressed and from how far, what the speaker does with the words (ordering, begging, mocking), which audible things show it, and every sound that is not a word. Compare the answers with your notes.
2. **Words and takes, with the script.** For every line. For a character add their [reference](elevenlabs-voices.md#record-the-choice) as a marked clip. Ask for the words spelled as they sound, each deviation from the script, damaged starts or ends, stray sounds, what separates the takes of one line, and whether each sounds like the person in the reference. For a line with several takes describe the scene as well, and ask for two scores out of 10 per take: how well the acting fits the scene, and how natural it sounds.
3. **Doubtful words, alone.** For each word that came back wrong, and for hard words in shouted or whispered lines that will ship. Have only that word played, several times, and ask which of two spellings is closer: the right one and the wrong one, without saying which is expected. Put in a take where the word is clean. If the wrong spelling wins, use another take. If the answers of two calls differ, the word is unclear: prefer a take where it is clean, and otherwise tell the user which word to listen to. An everyday spoken form is not a wrong word: 부엌에 said as “부어게” is how many people talk, and it counts only for a role that must speak careful standard Korean.

Judge the acting by these points:

| Point | It fits when |
| --- | --- |
| Spoken, not read | It sounds said to someone at that moment. Equal stress, equal pauses and the same fall at the end of every sentence are signs of reading aloud, most often in ordinary lines |
| Feeling | Named without the script, it is what the scene needs. Anger is not contempt, and an order is not a cry of alarm |
| Change | It turns at the intended word and still sounds like one breath of one person, not like two recordings |
| Strength | It suits the moment up to the last word. Louder is not better, and a wounded man does not recover in mid-sentence |
| Listener | The distance and the action can be heard: a whisper to a neighbour, a command to a troop, a call across a gap |
| Voice | Breath, pitch, pace and tension carry the feeling, not the words alone |
| Same person | Age, timbre and accent stay the character's, also when whispering, crying or sulking. Judge against the reference |

### Choosing among takes

Listening is there to throw out what fails, not to rank what is good. This holds for the takes of a line; [choosing a voice](#choosing-a-voice) for a character has its own rules.

1. **Throw out** every take with a wrong or broken word, another feeling, a missing laugh, sob or whisper that was asked for, a noise that does not belong, or a voice that sounds like someone else. A little less force, a flatter phrase or a breathier word is a difference, not a fault, as long as the feeling stays the same: such a take falls out only by rule 2.
2. **Drop those far behind.** Add the two scores of step 2. A take four points or more below the best one of the same call is out too.
3. **What is left counts as equal.** Use the take with the fewest weak points you can name, or simply the first. Do not stop to ask the user, and do not make more takes to gain a point.
4. **If none is left,** repair the cause before making another take, within the agreed number and budget: another direction for a wrong feeling, another `seed` for a misread word.

The user chooses only when they asked to; then play them the takes that remain, without scores. Unused takes stay in their revision folder, so a later change costs nothing.

Say what happened: which fault ruled a take out, or that the remaining ones were about equal and you used one of them. Call a take the best only if the others fell out by rule 2, and name what is still weak in the delivered one.

Save the outcome for every delivered take with `review`: `method` names the listener and the steps, `findings` holds the reason and the weak points, `untested` what nobody checked. `pass` needs a finished listening without an open fault. A named weak point, such as a slightly flat phrase, does not prevent it; a fault that rule 1 throws out does. A doubtful word stays in `findings`. `repetition: pass` needs the full cycles, not only the join.

Observed on 2026-12-30 with Korean v4 lines and one audio-capable model; no person checked the answers. Without a script it named the intended feeling in all 22 delivered lines. It also told startled, commanding and pleading versions of one identical sentence apart, 6 of 6, so it did not only read the words. For pronunciation the same open question was weak: asked to write down whole lines, it repaired what it heard and found only 3 of 8 faulty words. Asked about the word alone, it confirmed all 8 in that round. It also heard a wrong consonant in a chosen take that steps 1 and 2 had called clean; a later call leaned the other way, and a new take with another seed was clear.

Observed on 2026-12-31: one person heard 12 pairs of Korean lines without knowing the tool or the scores, and picked the better one or “about the same”. An audio-capable model had scored both clips of a pair in one call, acting plus naturalness.

| Pairs | Difference in the score | The person chose |
| --- | --- | --- |
| 4, where the model said that one clip missed the whisper or the tears | 6–8 | The model's side in all 4 |
| The other 5 with the same voice | 1.5–5 | About the same in 4, the other side in 1 |
| The other 3, with two different tools | 2–3 | The model's side in all 3 |

The model does not repeat small differences either. When it met the same two files again in another call (any two clips, also of different lines), a difference below 2 kept its direction in 54% of the comparisons, one of 4 or more in about 95%. This is one person and few pairs, and a lead of 5 between two shouts still sounded the same to them, so four points is a working limit, not a measured one.

## Playback contract

Use the manifest's `playback` fields for the selected intent, 2D/3D placement, variation no-repeat, pitch/gain ranges, max voices, cooldown, music lowering, sync anchor and notes. Max voices and cooldown count for the game event, across all its recordings; [starting values](sound-design.md#crowded-scenes) are in the design guide. Defaults are neutral starting values. These are suggestions until an actual engine adapter implements them. No engine is chosen for an unknown target.

For requested integration, inspect the project's real events, mixer buses, import settings, asset conventions and target platforms. Preserve working project conventions. Register/trigger the new audio and verify the affected scene or operation. A file copying successfully does not establish playback correctness. Choose export sample rate, channel layout and runtime compression from the project's needs.

## WAV or OGG

Each delivered take has both, with the same length, sample rate and channels. `master.wav` is the master for every later edit; `master.ogg` (Vorbis, quality 6) is the small copy for builds that ship files as they are. The project's existing convention comes first. Otherwise:

| Target | Put into the project |
| --- | --- |
| Unity, Unreal | WAV. The engine compresses it for the build |
| Godot | WAV for short, frequent effects; OGG for music, ambience and long lines |
| Web, or anything that ships files unchanged | OGG |
| Unknown | Both, saying which is for what |

- **Loops:** use the WAV or the OGG. MP3 can add silence at the ends and break the join.
- **Older iPhones:** Safari on iOS plays OGG from 18.4 (caniuse, checked 2026-12-29). If the game must run on earlier versions, make an AAC copy from the WAV as well. AAC can also add silence at the ends, so check loops again in that format.
- **No OGG in the take:** the job lists a warning and the WAV is still complete; FFmpeg needs `libvorbis`. Revisions made before 2026-12-29 have only the WAV; an `edit` with nothing but `name` and `source` gives a new revision with both.

A review belongs to the WAV's hash. The equal length is checked on export; how the compressed copy sounds is not, so listen to it when the OGG is what ships.

## 3D animation cues

Observe clip names, duration, contact poses/action times and existing animation events. Bind a sound to the intended action (foot contact, hit, latch or spell release), not an arbitrary evenly spaced time. Record clip identity/hash, event time in seconds, sound take/hash, emitter or attachment when observed, and any offset/cadence decisions. Recheck after animation or audio timing edits.

Keep mesh/rig generation in the 3D workflow; audio-only requests do not authorize regenerating or editing that asset. A cue sheet can be delivered without modifying an unknown engine. Cue metadata, a preview synchronized to animation and an event tested in-engine are different evidence. The core audio runtime does not automatically embed audio in GLB or create a target-engine adapter.

Delivery should identify intended files, why any variants exist, relevant playback settings, and the separate completed/unreviewed checks. Link or render playable audio where supported. Keep detailed receipts in the artifact rather than forcing implementation details into the game's UI.
