# Designing usable game sounds

## Effects and ambience

Describe the audible cause: action, material, force, motion, perspective, acoustic space and decay. “A polished game sound” gives little control. A single event should not accidentally become a sequence, soundtrack or voice line. State only useful exclusions. Keep a related set's material, weight, distance and room consistent while allowing natural differences in individual takes.

| Use | Decisions that affect the result | Useful review |
| --- | --- | --- |
| Footsteps / Foley | Surface, footwear/body weight, gait, recording distance; separate contacts if game events trigger each one | Alternating contacts, sequence at actual cadence, no identical repeated accent |
| Impact / weapon | Whoosh/attack, body/material response and tail where needed; choose one combined cue or independently triggered layers | Contact alignment, readability in combat, overlapping tails and voice count |
| UI | Information hierarchy and shared tonal identity; size/duration appropriate to frequency of use | Repeated navigation, confirm/error distinction, fatigue and excessive sharpness |
| Creature / nonverbal bark | Species/size/effort, recognizable vocal identity, no unintended words | Identity across variations, natural onset/breath, no harsh artifacts |
| Ambience | Stable environmental bed plus optional rare events; spatial coverage and time/weather | Several complete cycles, obvious repeated landmarks, seam, stereo image and phase |

For variation sets, independent performances matter more than pitch shifts of one take; see [repeated sounds](#repeated-sounds) for the number. Do not randomize character identity, musical tuning or critical telegraph timing. In-engine anti-repeat, cooldown and concurrency remain metadata until implemented and tested.

For a bed of a single source, describe that source and where the listener stands, and leave out the name of the venue, which can bring its own noises along. On 2026-12-31 “night rain heard from inside a small old Korean tavern” came back as clatter and murmur, although voices were excluded; “rain right under a roof edge, only water” came back as rain. That is one try each: a first thing to change, not a proven rule.

A looping environment can use a continuous bed with sparse one-shots on separate timers. Do not bake a conspicuous birdcall or metal clang every few seconds into a short loop unless that repetition is intentional. For long ambience, generate suitable segments and author the continuity locally; do not pretend an endpoint accepts a longer request than its limit.

Local layers can repair a missing transient, resonance or spatial tail without replacing the entire asset. Preserve every layer's source and the mix operation. Check the mix at game playback gain, not just isolated and loud. Do not use universal loudness targets for every effect; attack peak, perceived weight and interaction with other sounds matter.

## Repeated sounds

Decide the number of recordings by how exposed the repetition is, not by the kind of sound:

| The sound | Recordings |
| --- | --- |
| Repeats in the open: steps, the player's main attack, a tool used over and over | 6; up to 12 when a ready-made set has them |
| Repeats under other sounds: ordinary hits in a crowded fight | 2–3 |
| Now and then: a door, a potion | 1–2 |
| Rare and recognizable: a reward, a boss roar | 1 |

- **The number decides how mechanical it sounds.** Heard blind by the Hub's listener on 2027-01-01 (10 = obviously the same recording): steps with 1 and 2 recordings scored 10 and 8–9, with 3 they scored 6–8, with 5 between 4 and 8, with 6 between 3 and 5, with 12 and 25 between 4 and 5. An ice attack with 2 and 5 scored 8–10 and 4–5. Sword hits inside a full fight scored the same with 1 as with 8.
- **Pitch does not replace recordings.** One step varied by ±1.2 semitones still scored 10.
- **The length decides how blurred it gets.** Attacks that follow each other within a second need a short sound of about half a second, or a tail that the next one cuts off. At full length of 1–2 seconds the same attacks ran into each other (6–8 out of 10 for blur, against 2).
- **Order:** never the same one twice in a row (`avoid_immediate_repeat`). Leaving out the last three instead gained one point at most, and a shuffled round of all recordings nothing. Draw left and right steps from one common pool: three left and three right in strict turn scored 5–9, the same six mixed 3–5.
- **One striking detail gives a recording away**, such as a squeak or a double crunch. In a small set leave that take out.

Ready-made sets are often found among [free recordings](free-sounds.md). When you generate a set, make separate takes of one brief, not one take with pitch changes.

## Crowded scenes

Without limits a busy fight piles up dozens of sounds, overloads and buries the important ones. Give every frequent event a limit and a gap in `playback`. They count for the event, across all its recordings, not for each file. Starting values:

| Event | `max_voices` | `cooldown_ms` |
| --- | --- | --- |
| Clicks, pickups | 3 | 40–70 |
| Steps | 3 | 120 |
| Hits, swings | 4–5 | 50–60 |
| The player's attacks | 3 | 70–100 |
| Explosions, monster deaths | 4 | 100 |
| Monster attack and pain cries | 3 | 150–180 |
| The player's pain cry | 1 | 450 |
| Reward, level up, quest | 2 | 250–500 |
| Boss roar | 1 | 1000 |

**Lower the music for the few sounds that must not be missed**, such as a rare drop, a level up or a boss roar: `music_duck_db: -4` while the sound plays, for 3 seconds at most, easing in and out over about 0.15 seconds. Do not give it to frequent sounds; the music would pump.

The values come from one finished action game and were tried on 2027-01-01 on three of its recorded fights, mixed with sounds from this library. In the busiest 22 seconds of each, limits and gaps alone brought the most sounds at once from 39, 33 and 21 down to 16, 14 and 19, and peaks of up to 7 dB over full scale down to about -3 dBFS, while 3.5–5.4% of all sounds in the three sessions were left out. Lowering the music lifted the important sounds by another 1.5–3.8 dB against the rest. That was a calculated mix, not a running engine: implement the values there, play the busiest scene and adjust.

## Dialogue and barks

Use the requested language and exact intended words. For Korean, check pronunciation of names, spacing-sensitive phrases, numbers, particles and natural sentence endings. Describe acting in the backend's supported controls; do not put explanatory prose into the spoken script accidentally.

Preserve an accepted voice with its provider and model. For a new one follow [voices with ElevenLabs v4](elevenlabs-voices.md): a designed voice for a named character, a native speaker from the library for the rest. Keep voice ID, model and relevant settings in the brief. Do not assume every voice sounds equally convincing in every language, or that a longer acting direction improves character fit.

For shouting, panic and other extremes, follow [strong emotion](elevenlabs-voices.md#strong-emotion-and-shouting): settle the tone from the scene first, give one short direction, then check the tone and every word of several takes.

Check consonants, breaths, pace, emotion and character continuity through actual listening. ASR can flag missing/wrong words; it cannot establish natural acting. Do not compress speech into an arbitrary duration without checking intelligibility. For animation timing, align the selected audio afterwards or use a supported alignment tool when needed; no lip-sync or phoneme timing is created by the basic TTS adapter.

## Local finishing

Keep the raw provider file and edit a new revision. Trim unwanted padding without cutting the intended attack or tail. Use short fades where they fix a click; do not soften every transient automatically. Apply EQ, noise repair, gain, limiter or reverb only to address the audible problem, and retain the authoring settings.

For a requested imposing boss-room sound, compare the accepted performance with a short room and a longer hall. Keep the direct voice centered and clear, separate the reverb onset with pre-delay, filter excess low/high-frequency reverberation, and reduce the wet level during speech when masking hurts consonants. Preserve the complete tail, exact recipe and dry source; match listening levels without treating the audition level as a production target. These are spatial finishing experiments, not new performances or proof of better model acting. Reverb cannot turn an unsuitable childlike or playful performance into an accepted adult boss voice. Use the user's preferred take and preserve rejected examples without using them as the next anchor. Stereo previews require a separate engine spatialization decision before integration.

The core loop crossfade blends the two ends at an even level and rotates the start. It smooths steady textures, but can still leave a phase change, a change of character between the ends or a rhythmic mismatch. Inspect the resulting loop over repeated playback and have [its join heard](review-integration.md#listening). Music often needs bar/phrase-aware editing rather than this generic crossfade.

For 3D point sources, mono may suit engine spatialization. Stereo can be right for beds, music and designed wide cues. Choose from the target's actual playback model; do not collapse supplied stereo solely for consistency.
