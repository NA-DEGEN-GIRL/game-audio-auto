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

Review each requested take that will be delivered. Inspect onsets/tails for cuts, unwanted extra events, noise or metallic artifacts, perspective, identity consistency and suitability at the intended gain. Repetition review should include relevant spacing and overlap; BGM/ambience loops need multiple cycles. If the game mixes cues together, evaluate masking at the actual mix level.

Only an audio-capable perception tool or actual listener report establishes listening evidence. Playing/rendering a player for the user is not proof the agent heard it. ASR and spectral images are diagnostic aids. An agent that cannot hear may use the `hub-audio-understanding` skill: pass the takes as separate, shuffled files with neutral names (`01.wav`, `02.wav`) and do not say which take is which. `hub-video-understanding` is for sound that must fit a picture. Speech follows [listening to a spoken line](#listening-to-a-spoken-line). Scores vary between sessions, so rely on differences found within one session. If listening is unavailable, deliver/play a preview, leave `listening: unreviewed` and state what remains for a listener. Do not silently turn user feedback on one take into approval of all variants.

The `review` command stores `audio_sha256`, statuses, method, listened ranges, evidence, findings and untested criteria in a sidecar; prior review records are preserved. New audio revisions begin unreviewed. Status `pass` cannot be inferred from empty warnings. Source hashes protect provenance, not aesthetic quality.

## Choosing a voice

For the candidates of one character, before any line is made. Put them all into one call, shuffled and numbered, each at one constant gain so that loudness does not decide. Two separate calls:

1. **Without the description.** Per clip: age, pitch, texture, pace, manner and accent, whether it is one person throughout, and every artifact.
2. **With the role.** What the character is, what they must be able to do, and also a clip of every voice already chosen for the cast. Which candidates fit, which hold up in the loudest and the quietest part, which could be confused with someone else? For a new cast, compare the favourites of all characters with each other at the end.

First rule out: artifacts, a voice that changes into another person, an accent that does not belong to the role, a loud or quiet part it cannot do. Then rank the rest by fit and by distance from the cast. Give the user the reason in words, not a score.

## Listening to a spoken line

For speech from any provider. The questions are the same for a person and for a listening tool; several lines fit into one call (12 worked). First write down for yourself what the line has to do: the feeling, the word where it changes, how strong it is, who hears it and from how far. Then ask in this order, each step in its own call, because a later step gives away the answer to an earlier one.

1. **Feeling, without the script.** For every line; an ordinary one has a listener and an attitude too, and reading aloud is a fault. Shuffle the clips and reveal neither script, scene nor intention. Ask for the feeling at the start and at the end, its strength, the word where it changes, who is addressed and from how far, what the speaker does with the words (ordering, begging, mocking), which audible things show it, and every sound that is not a word. Compare the answers with your notes.
2. **Words and takes, with the script.** For every line. For a character add their [reference](elevenlabs-voices.md#record-the-choice) as a marked clip. Ask for the words spelled as they sound, each deviation from the script, damaged starts or ends, stray sounds, what separates the takes of one line, and whether each sounds like the person in the reference.
3. **Doubtful words, alone.** For each word that came back wrong, and for hard words in shouted or whispered lines that will ship. Have only that word played, several times, and ask which of two spellings is closer: the right one and the wrong one, without saying which is expected. Put in a take where the word is clean. If the wrong spelling wins, use another take. If the answers of two calls differ, the word is unclear: prefer a take where it is clean, and otherwise tell the user which word to listen to.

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

A wrong or broken word, another feeling, a missing laugh or sob that was asked for, or a voice that sounds like someone else rules a take out. The other points rank the takes that remain. Tell the user why the chosen one won and what is still weak in it.

Save the outcome for every delivered take with `review`: `method` names the listener and the steps, `findings` holds the reason and the weak points, `untested` what nobody checked. `pass` needs a finished listening without an open fault; a doubtful word stays in `findings`.

Observed on 2026-12-30 with Korean v4 lines and one audio-capable model; no person checked the answers. Without a script it named the intended feeling in all 22 delivered lines. It also told startled, commanding and pleading versions of one identical sentence apart, 6 of 6, so it did not only read the words. For pronunciation the same open question was weak: asked to write down whole lines, it repaired what it heard and found only 3 of 8 faulty words. Asked about the word alone, it confirmed all 8 in that round. It also heard a wrong consonant in a chosen take that steps 1 and 2 had called clean; a later call leaned the other way, and a new take with another seed was clear.

## Playback contract

Use the manifest's `playback` fields for the selected intent, 2D/3D placement, variation no-repeat, pitch/gain ranges, max voices, cooldown, sync anchor and notes. Defaults are neutral starting values. These are suggestions until an actual engine adapter implements them. No engine is chosen for an unknown target.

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
