# How this site is built

Everything here is open: the recordings, the song histories, the research database, the tools that check it, and the code of this site. You can read it all, copy it, and correct it.

## Where the songs come from

Laurence founded ourchants.org and gathered these recordings, lyrics and chords from the singers and circles named on each song. When that site went offline, its files were kept. There are 193 recordings of 180 songs. The audio is served exactly as it was gathered: nothing is cut, cleaned or retuned, because a slow verse, a wavering note or a room's echo is part of how a song was sung.

## How a fact gets onto a page

Every statement about a song, who made the words, who made the tune, who carried it, where it is sung, is stored as a **claim**, and a claim is refused unless it carries its evidence: a link, the passage quoted from it, and who recorded it.

- **Grades** say how strong a piece of evidence is, from 5, our own hypothesis, up to 1, a dated record such as a book, a hymnal or an album. Grade 4, two tunes measured as alike, is never accepted as proof that one came from the other.
- **Proposed** means one source so far. **Verified** means two independent sources agree. Two pages that copy each other count as one.
- **Nothing is overwritten.** A wrong claim is rejected with its reason and stays in the record. Rival credits stand side by side until the evidence settles them.
- **"We don't know" is an answer.** Where we looked and found nothing, the page says so, and says what we looked for.
- **No one is quoted from memory.** A quote appears only if it was read in the source it is credited to.

The research was done with Claude, an AI model made by Anthropic, working under these rules: it reads each source before citing it, and it cannot hear, so anything about how a recording sounds comes from a named person who listened.

## How the site is put together

1. **The research database** is one file, `research/claims.jsonl`, written only through a small program, `chants.py`, that enforces the rules above and refuses anything that breaks them.
2. **The export** (`export_site.py`) turns the database and the song histories into three files the site reads: `songs.json`, `people.json` and `site.json`. It also lines up each song's chords with its lyrics to make the lead sheets. Where chord and lyric lines don't match, it shows the chord progression instead of guessing.
3. **The data and the audio** are published from a public GitHub repository through GitHub Pages, so anyone can download them or build something else from them.
4. **The site** was built with Lovable and reads those files directly. It can save songs to your device for listening offline.

## Corrections and requests

The form on each song opens an issue on GitHub. A small automated step labels it by kind, a correction, a missing credit, lyrics, a recording, a new song or a take-down request, so the right person sees it. Take-down requests come first. You can also open an issue on GitHub yourself, or read every past one.

## Rights

The code is free to reuse under the MIT license. The song histories and the database are free to reuse with credit, under Creative Commons Attribution 4.0. The recordings, lyrics and chords are not ours to license: they belong to the people who made and sang them, and every one is credited on its page. If you made or sang something here and want it credited differently or taken down, ask through the form.
