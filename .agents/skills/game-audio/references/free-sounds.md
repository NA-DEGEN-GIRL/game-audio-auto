# Free recordings

About 16,000 recordings from three public collections can be searched and brought into the library without generating anything: a CC0 sound library, a mirror of OpenGameArt's CC0 effects, and Meta's Oculus audio pack. Nothing is uploaded, and no key or credits are needed.

## When to use them

| Sound | First choice |
| --- | --- |
| Short, simple and frequent, needing several recordings: steps, hits, clashes, swings, pickups, coins, bottles, clicks, pages, splashes | Free recordings |
| A plain single event or a steady bed of one source, such as fire or rain | Generate; free is a fair second look |
| Several connected stages (latch, creak, thud), a named creature, a specific place or style | Generate |
| A sound that joins a set already made | The source of that set |

What the user said comes first. A named generator, or a wish for newly made sounds, rules the free search out for those sounds. “무료 소리로” or “무료 음원에서 찾아줘” is binding the other way: if nothing fits, say so and do not generate instead.

Without such a word, give the search a fixed effort: a few searches and one listening call per set. If nothing convinces, generate with the default tool. Say in one line which sounds are free recordings.

Poorly covered so far: wolves, horses, water wheels, tavern crowds, Korean instruments. Music and speech are not part of the search.

## How

```sh
python -m game_audio.cli free-search step,footstep stone,concrete --min-takes 4
python -m game_audio.cli free-get ID --takes 1-5 --output /project/.work/listen
python -m game_audio.cli free-import ID --name step_stone --takes 1-3,5 --trim --peak-db -6 --channels mono --max-voices 3 --cooldown-ms 120
```

1. **Search** with English words. Commas separate alternatives, and every argument must match. `--without` excludes words, `--min-takes` asks for sets with enough recordings. A result is a set: files of one pack that differ only in their number. The first search downloads the lists, which takes a few seconds.
2. **Get** the two or three most promising sets. The command measures each file and names what numbers show: silence or a slow start, a cut end, several events in one file, clipping. `--output` writes listening copies with neutral names, raised to one peak, for a folder the listener can read.
3. **Have them heard before choosing**, blind, as in [listening](review-integration.md#listening): what makes the sound, which takes belong together, which sticks out. This step is not optional here, because the names mislead. Of 24 files picked by name, about 9 clearly held what the name said; one “open chest” was a short tune. Files that share a name can also hold different gestures: among three “sword clashes” one was a blade sliding along another. Leave such a take out.
4. **Import** the chosen takes. `--trim` cuts the silence at both ends and keeps the attack; leave it out for loops. `--peak-db` gives the whole set one gain, so that soft and hard takes keep their difference. Packs differ by up to 30 dB, so set a level for every set. A file with several events is imported whole and cut with [`edit`](runtime.md#import-and-local-editing) at the times `free-get` reported.

Left and right feet, or light and heavy blows, can be separate sets of one pack. Import each under its own name (`step_stone_l`, `step_stone_r`). Left and right then play as [one common pool](sound-design.md#repeated-sounds), which sounds less mechanical than taking turns; light and heavy blows stay two choices of one event.

Then continue as with any other sound: check it, have the delivered files heard, save the review.

- **One pack per event.** Ten sword blows from one pack sounded like one weapon; the same from five packs did not, even at equal level.
- **Results marked “made by code”** come last in the list. The six that were tried sounded artificial.
- **Loops:** of six free loops heard blind across their join on 2027-01-01, none had a join the listener could name. Check yours all the same.

## Credit

The search shows sounds that need no credit line. `--with-credit` adds Meta's pack, which needs one. It is worth it for well-sorted steps, doors, ambiences and character cries; say so, and put the line from the result into the game's credits and the delivery.

Every import records the address, page, licence and credit line in the manifest's `origin`, and edited versions keep them. When you mix several recordings into one file with other tools, import the mix with the [`origin`](runtime.md#import-and-local-editing) of the main part and name the others, with their credit lines, in `credit` and `notes`.

## Layering and references

**Layering** several free recordings worked for a roar (troll, bear, gorilla, low rumble, breath: as good as the generated one) and failed for a chest, whose latch, creak and thud stayed three separate sounds. Try it for one dense sound, not for a sequence.

**As a reference** a free or existing recording helps to generate more of its kind. No generator here accepts the file, so pass it on in words: have it described blind (stages with times, material, weight, brightness, space, decay), measure onsets, decay and main pitch, and write that into the prompt and its timed `sections`. In a test with two takes each, likeness to the original rose from 4 to 8–9 out of 10 for a bell and from 4–5 to 5–7 for shattering ice. It makes a sound more alike, not better in itself.

All scores here come from the Hub's listener on 2027-01-01 with few samples; no person checked them.
