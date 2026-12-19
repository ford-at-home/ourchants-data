"""Source of the data model. Edit ATTRS, then run: python3 tools/make_model.py
Writes model/attributes.json (read by tools/chants.py) and docs/data-model.md."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EAR, DOC, MEAS, ORAL = 'listening', 'document', 'measurement', 'oral'
R, S = 'recording', 'song'
LAYER = 'words|melody|style|ceremony use|chain'
ROLE = 'maker|receiver|arranger|translator|singer|carrier|publisher|uploader|community|other'
def a(key, level, typ, what, confirm, many=False, fields=None, vocab=None, timed=False, added=False):
    return dict(key=key, level=level, type=typ, many=many, fields=fields or {}, vocab=vocab or [], timed=timed,
                confirm=confirm, what=what, added=added)
ATTRS = [
 # SOUND
 a('sound.scale_mode', R, 'object', 'Scale or mode, with the notes actually sung.', [MEAS, EAR], fields=dict(name='text', tonic='text?', degrees_cents='numbers?')),
 a('sound.range', R, 'object', 'Lowest and highest sung notes (MIDI numbers; decimals allowed).', [MEAS, EAR], fields=dict(low_midi='number', high_midi='number')),
 a('sound.contour', R, 'object', 'Shape of the melody, phrase by phrase if it changes.', [MEAS, EAR], many=True, fields=dict(shape='text', detail='text?'), timed=True),
 a('sound.between_pitches', R, 'object', 'Notes that sit between standard pitches. Record where they sit; do not round them.', [MEAS, EAR], many=True, fields=dict(degree='text', cents_from_standard='number', stable='text?'), timed=True),
 a('sound.tempo', R, 'object', 'Typical pulse in beats per minute, with the slowest and fastest. Free rhythm has no tempo: leave this empty and say so in sound.meter.', [MEAS, EAR], fields=dict(median_bpm='number', low_bpm='number?', high_bpm='number?')),
 a('sound.meter', R, 'enum', 'Meter, or free rhythm.', [MEAS, EAR], many=True, vocab=['free', 'duple', 'triple', 'compound', 'additive', 'mixed', 'ambiguous'], timed=True),
 a('sound.rhythm_layers', R, 'object', 'Each layer of rhythm sounding at once.', [EAR], many=True, fields=dict(layer='text', pattern='text', relation='text?'), timed=True),
 a('sound.tempo_change', R, 'object', 'Where the performance speeds up or slows down. Data, never corrected.', [MEAS, EAR], many=True, timed=True,
   fields=dict(direction='faster|slower', manner='gradual|sudden', from_bpm='number', to_bpm='number', cause='performers|tape or equipment|unknown')),
 a('sound.tempo_curve', R, 'series', 'Tempo over the whole recording: a CSV in data/series/ with columns seconds,bpm.', [MEAS, EAR]),
 a('sound.form', R, 'enum', 'How the song is built.', [EAR, DOC], many=True, vocab=['call and response', 'verse and refrain', 'lined out', 'strophic', 'repeated cycle', 'litany', 'medley', 'spoken', 'instrumental', 'other'], timed=True),
 a('sound.section', R, 'object', 'One section, with start and end.', [EAR, MEAS], many=True, fields=dict(label='text', role='text?'), timed=True),
 a('sound.texture', R, 'enum', 'How the voices relate. Heterophony is voices overlapping with small differences.', [EAR], many=True, vocab=['solo', 'unison', 'octaves', 'harmony', 'heterophony', 'drone', 'counterpoint'], timed=True),
 a('sound.voice_quality', R, 'object', 'Ornaments, moans, shouts, slides, vibrato and the like, and who does them.', [EAR, MEAS], many=True, fields=dict(quality='ornament|moan|shout|slide|vibrato|whistle|falsetto|breath|growl|other', detail='text?', voice='text?'), timed=True),
 a('sound.percussion', R, 'object', 'Each percussion part and its pattern.', [EAR, MEAS], many=True, fields=dict(part='clap|stick|foot|drum|rattle|leaf rattle|other', pattern='text', detail='text?'), timed=True),
 a('sound.instrument', R, 'text', 'Instruments heard.', [EAR, DOC], many=True, timed=True, added=True),
 a('sound.chords', S, 'text', 'Chord chart, for learning the song.', [EAR, MEAS], many=True, added=True),
 # TEXT
 a('text.lyrics', S, 'text', 'The words as documented for the song.', [EAR, DOC, ORAL], many=True),
 a('text.transcript', R, 'object', 'The words sung in this performance, line by line.', [EAR, ORAL], many=True, fields=dict(line='text', voice='text?'), timed=True),
 a('text.difference', R, 'object', "How this performance's words differ from the documented ones.", [EAR, ORAL], many=True, fields=dict(documented='text', sung='text'), timed=True),
 a('text.line_status', R, 'object', 'Whether a line is fixed or improvised by the leader. Needs two or more performances, or a singer who says so.', [EAR, DOC, ORAL], many=True, fields=dict(line='text', status='fixed|improvised|varies', basis='text'), timed=True),
 a('text.language', S, 'text', 'Language or languages.', [EAR, DOC, ORAL], many=True),
 a('text.dialect', R, 'text', 'Dialect or regional variety.', [EAR, DOC, ORAL], many=True),
 a('text.pronunciation', R, 'object', 'Pronunciation worth recording.', [EAR, DOC, ORAL], many=True, fields=dict(word='text', sounded='text', note='text?'), timed=True),
 a('text.translation', S, 'object', 'Translation, and whose it is.', [DOC, ORAL], many=True, fields=dict(language='text', text='text', translator='text?'), added=True),
 a('text.scripture', S, 'object', 'Scripture or sacred text behind the words, from any tradition.', [DOC], many=True, fields=dict(line='text', source='text', relation='quotation|paraphrase|allusion')),
 a('text.shared_verse', S, 'object', 'A verse that also occurs in another song.', [DOC, EAR], many=True, fields=dict(verse='text', also_in='text')),
 a('text.syllables', S, 'object', 'Syllables without word meaning. Say who says they have none: a word in an unfamiliar language is not a vocable.', [DOC, ORAL], many=True, fields=dict(syllables='text', basis='text')),
 # PERFORMANCE
 a('performance.performer', R, 'text', 'Who is heard singing or playing. A name in a filename may be the teacher or the collector instead.', [DOC, ORAL, EAR], many=True, added=True),
 a('performance.function', R, 'enum', 'What the singing was for.', [DOC, ORAL, EAR], many=True, vocab=['worship', 'work', 'funeral', 'healing', 'celebration', 'ceremony', 'teaching', 'stage', 'studio', 'other']),
 a('performance.place', R, 'text', 'Where it was sung.', [DOC, ORAL]),
 a('performance.date', R, 'date', 'When: YYYY, YYYY-MM or YYYY-MM-DD.', [DOC, ORAL]),
 a('performance.occasion', R, 'text', 'The event.', [DOC, ORAL]),
 a('performance.role', R, 'object', 'Who did what.', [DOC, ORAL, EAR], many=True, fields=dict(role='leader|responder|percussion|instrument|speaker|other', who='text', detail='text?')),
 a('performance.movement', R, 'object', 'Movement or dance, and how it relates to the rhythm.', [DOC, ORAL], many=True, fields=dict(movement='text', relation_to_rhythm='text?'), timed=True),
 a('performance.participation', R, 'object', 'What the congregation or audience does.', [DOC, ORAL, EAR], many=True, fields=dict(who='text', does='text'), timed=True),
 # HISTORY
 a('history.community', S, 'text', 'Community the song comes from, by the name it uses for itself where known.', [DOC, ORAL], many=True),
 a('history.region', S, 'text', 'Region of origin.', [DOC, ORAL], many=True),
 a('history.site_category', S, 'text', 'Category given by the old OurChants site. A filing label, not an origin.', [DOC], many=True, added=True),
 a('history.composer', S, 'text', 'Composer, or who is said to have received the song.', [DOC, ORAL], many=True, added=True),
 a('history.lyricist', S, 'text', 'Author of the words.', [DOC, ORAL], many=True, added=True),
 a('history.year_composed', S, 'date', 'When the song was made.', [DOC, ORAL], added=True),
 a('history.taught_by', R, 'object', 'Who taught the song to this performer.', [DOC, ORAL], many=True, fields=dict(learner='text', teacher='text', when='text?')),
 a('history.related_song', S, 'object', 'A related song, and how.', [DOC, EAR, MEAS], many=True, fields=dict(song='text', relation='text')),
 a('history.tune_family', S, 'text', 'Tune family.', [DOC, EAR, MEAS], many=True),
 a('history.source_note', S, 'text', 'Where the old site said the song came from.', [DOC, ORAL], many=True, added=True),
 a('history.collector', R, 'text', 'Who recorded it.', [DOC, ORAL], many=True),
 a('history.equipment', R, 'text', 'Recording equipment.', [DOC, ORAL], many=True),
 a('history.edit', R, 'object', 'Edits made to the recording: cuts, fades, speed, noise removal.', [MEAS, DOC, EAR], many=True, fields=dict(edit='text', detail='text?'), timed=True),
 a('history.published_on', R, 'text', 'Album or publication.', [DOC], many=True, added=True),
 # LINEAGE (Ford approved the fields 2026-12-16; see docs/lineages/README.md). Grade 4 is refused here: computed similarity is never descent.
 a('history.travels_as', S, 'object', 'A label the song travels under, and whether the evidence supports it.', [DOC, ORAL], many=True, fields=dict(label='text', supported='yes|partly|no|unknown', layer=LAYER + '?', part='text?')),
 a('history.credit', S, 'object', 'One person or group and their role in one layer. Rival credits are separate claims.', [DOC, ORAL], many=True,
   fields=dict(who='text', role=ROLE, layer=LAYER, grade='grade', part='text?', when='text?', detail='text?', credit_kept='yes|no|partly|unknown?')),
 a('history.change', S, 'object', 'What a carrier changed, including mishearings.', [DOC, EAR, ORAL], many=True, fields=dict(layer=LAYER, change='text', grade='grade', part='text?', by='text?')),
 a('history.search', S, 'object', 'Looked and not found, or ruled out. Empty means not yet looked.', [DOC, ORAL], many=True, fields=dict(sought='text', result='not found|ruled out', detail='text', layer=LAYER + '?', part='text?')),
 a('rights.holder', R, 'object', 'Who holds rights, and in what.', [DOC, ORAL], many=True, fields=dict(holder='text', covers='recording|composition|words|arrangement')),
 a('rights.community_permission', R, 'object', 'What the community of origin permits, in its own terms.', [DOC, ORAL], many=True, fields=dict(permission='granted|granted with limits|refused|asked, no answer|not asked', community='text', terms='text?')),
 a('rights.may_publish', R, 'enum', 'Whether the audio may go on a public site. Empty means no.', [DOC, ORAL], vocab=['yes', 'yes, with conditions', 'no']),
]
LINEAGE = ('history.travels_as', 'history.credit', 'history.change', 'history.search')
GROUPS = [('Sound', ('sound.',)), ('Text', ('text.',)), ('Performance', ('performance.',)), ('History', ('history.', 'rights.')), ('Lineage', LINEAGE)]
LINEAGE_DOC = '''How the hand-traced pages in `docs/lineages/` become claims. One table row is usually one claim; its sources are the evidence.

- **Layer:** words, melody, style, ceremony use or chain. **Part:** which part of the song (`"chorus"`, `"god verse"`, `"added lines"`); leave it out for the whole song.
- **Grade** (1 documented, 2 practitioner, 3 scholar, 5 hypothesis) is how strong the link is. It is separate from proposed and verified, which count independent sources. Grade 4, computed similarity, is refused: it is never proof of descent. Record it as `history.related_song` or `history.tune_family` with measurement evidence.
- **Rival credits** are separate `history.credit` claims. Nothing overwrites another.
- **Empty means not yet looked.** "Looked and not found" and "ruled out" are `history.search` claims. A wrong credit already in the file is rejected with `reject --reason`.
- **Already here, use them:** `history.related_song` (the song it came from), `history.tune_family`, `history.community`, `history.region`, `text.translation`, and for a recording `history.taught_by`, `history.collector` and `history.published_on`. `history.composer` and `history.lyricist` hold the old site's credits as found.
- **A doubtful label** goes in `travels_as` only. Use `search` with "ruled out" for a guess of ours that we tested and dropped.
- **Quotes:** never write a quote you have not read in the source. When loading from a lineage page, put the first source's URL in `--ref`, any others in `--note`, and start `--quote` with "Our summary, not the source's words:" followed by the page's text. Replace it with the source's own words before verifying.
- `show SONG` prints the lineage by layer.

Examples (`D` stands for `--kind document --ref URL --quote "passage" --by NAME`):

```
chants.py propose s-poncho-de-colores history.travels_as '{"label": "icaro", "supported": "no"}' D
chants.py propose s-poncho-de-colores history.credit '{"who": "Héctor Torres Becerra", "role": "maker", "layer": "words", "grade": 1, "when": "1966"}' D
chants.py propose s-poncho-de-colores history.change '{"layer": "words", "part": "chorus", "change": "va a llover duro heard as dura cholita bien", "grade": 1}' D
chants.py propose s-ancient-mother history.search '{"sought": "a Navajo source", "result": "not found", "detail": "hymnals and Libana 1986 give none"}' D
```

A carrier is a credit with role `carrier`, `publisher` or `uploader`, and `credit_kept` says whether the maker's name survived that step:
`{"who": "Reclaiming, Chants: Ritual Music", "role": "publisher", "layer": "chain", "grade": 1, "when": "1987", "credit_kept": "partly"}`.'''
def main():
    os.makedirs(ROOT + '/model', exist_ok=True)
    with open(ROOT + '/model/attributes.json', 'w') as f: json.dump(ATTRS, f, ensure_ascii=False, indent=1)
    o = ['# Data model', '', '<!-- Generated by tools/make_model.py. Edit there, not here. -->', '',
         'Ford set the four groups on 2026-12-16. Attributes marked * were added because the old site already held that information or the front end will need it.', '',
         '## How it fits together', '',
         '- **Song** (`data/songs.json`): the thing that gets sung. One song can have many recordings.',
         '- **Recording** (`data/recordings.json`): one audio file. Its title, singer and folder are filing labels, not verified facts.',
         '- **Claim** (`data/claims.jsonl`): one statement about a song or a recording, with its evidence. Every attribute below is filled by claims. The file is only ever added to; `tools/chants.py` writes it.', '',
         'A claim is `proposed` until independent evidence confirms it, then `verified`. It can also be `disputed` (sources disagree; both stay) or `rejected`. Empty means nobody has looked. Only verified claims are exported for the front end.', '',
         '## Evidence', '', '| Kind | What it is | Can confirm? |', '|---|---|---|',
         '| `measurement` | A number from software, with tool, version, settings and what it was computed from (`--basis`) | Yes, if computed from a different basis than the first |',
         '| `listening` | A named person listened and said so, quoted | Yes |',
         '| `document` | A source that was opened and read, with its address and the passage quoted | Yes |',
         '| `oral` | A named person with knowledge of the song said so, quoted | Yes |',
         '| `site-note` | The old OurChants database | No, starting point only |',
         '| `file-tag` | A filename or tag in the audio file | No, starting point only |',
         '| `machine-transcript` | Speech-to-text output | No, starting point only |', '',
         'The last column of each table below says which kinds can confirm that attribute.', '']
    for g, pre in GROUPS:
        o += [f'## {g}', '', '| Attribute | About | Value | What it holds | Confirmed by |', '|---|---|---|---|---|']
        for x in ATTRS:
            if not x['key'].startswith(pre) or (g != 'Lineage' and x['key'] in LINEAGE): continue
            v = ', '.join(f"{k}: {'1 / 2 / 3 / 5' if t == 'grade' else t}" for k, t in x['fields'].items()) if x['type'] == 'object' else ' / '.join(x['vocab']) or x['type']
            v = v.replace('|', ' / ') + (' (several)' if x['many'] else '') + (' (timed)' if x['timed'] else '')
            o.append(f"| `{x['key']}`{'*' if x['added'] else ''} | {x['level']} | {v} | {x['what']} | {', '.join(x['confirm'])} |")
        o.append('')
        if g == 'Lineage': o += [LINEAGE_DOC, '']
    o += ['A `?` after a type means optional. "Timed" claims can carry a start and end in seconds.', '']
    with open(ROOT + '/docs/data-model.md', 'w') as f: f.write('\n'.join(o))
    print(len(ATTRS), 'attributes')
if __name__ == '__main__': main()
