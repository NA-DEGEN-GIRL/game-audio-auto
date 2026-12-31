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

For variation sets, independent performances/texture variation usually matter more than large pitch shifts of one take. Use enough variations for the requested cadence and scope. Choose plausible gain/pitch ranges after listening; do not randomize character identity, musical tuning or critical telegraph timing. In-engine anti-repeat, cooldown and concurrency remain metadata until implemented and tested.

For a bed of a single source, describe that source and where the listener stands, and leave out the name of the venue, which can bring its own noises along. On 2026-12-31 “night rain heard from inside a small old Korean tavern” came back as clatter and murmur, although voices were excluded; “rain right under a roof edge, only water” came back as rain. That is one try each: a first thing to change, not a proven rule.

A looping environment can use a continuous bed with sparse one-shots on separate timers. Do not bake a conspicuous birdcall or metal clang every few seconds into a short loop unless that repetition is intentional. For long ambience, generate suitable segments and author the continuity locally; do not pretend an endpoint accepts a longer request than its limit.

Local layers can repair a missing transient, resonance or spatial tail without replacing the entire asset. Preserve every layer's source and the mix operation. Check the mix at game playback gain, not just isolated and loud. Do not use universal loudness targets for every effect; attack peak, perceived weight and interaction with other sounds matter.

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
