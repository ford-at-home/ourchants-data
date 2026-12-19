# OurChants data

Songs sung in ceremony and circle: recordings, words, chords, and where each song came from.

- `data/songs.json`: every song, its recordings, lyrics, credits and, where traced, its story.
- `data/people.json`: profiles of people behind the songs.
- `data/glossary.json`: plain definitions of the words a newcomer may not know.
- `audio/`: the recordings, named by recording id, exactly as received.
- `research/`: the research itself. `claims.jsonl` holds every claim with its evidence, including rejected ones and why; `songs/` and `people/` are the hand-written histories; `tools/` is the program that enforces the rules and builds this data. `how-it-is-built.md` explains it all.

Recordings, lyrics and chords were gathered by Laurence, who founded ourchants.org, from the singers and circles named on each song. Each recording is credited to its singer as ourchants.org credited it. The song histories are new research. Every credit carries its source and a grade: 1 documented, 2 practitioner, 3 scholar, 5 hypothesis. "Verified" means two independent sources agree.

## Corrections and requests

Use the form on the site, or open an issue here. Each request is labelled automatically by type. Wrong names, missing credits, a song that should be added or taken down: all welcome.

This repository is generated from the research library by `tools/export_site.py`. Edits here are overwritten; changes go through an issue.

## Reuse

See `LICENSE`. Code is MIT; the histories and research are CC BY 4.0; the recordings, lyrics and chords belong to the people credited on each song.
