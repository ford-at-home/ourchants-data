"""Export the public site data: songs, recordings, credits, stories and people.

    python3 tools/export_site.py OUTDIR [--audio]

Writes OUTDIR/data/{songs,people,site}.json and, with --audio, copies each
listening file to OUTDIR/audio/<recording id>.<ext>. Audio is copied byte for
byte, never altered. Ford decided on 2026-12-19 that everything is public,
attributed as it is elsewhere.
"""
import json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(__file__))
import chants
from urllib.parse import urlparse
from chord_sheet import sheet

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLIC_TOOLS = ('chants.py', 'make_model.py', 'export_site.py', 'chord_sheet.py', 'test_chants.py', 'test_chord_sheet.py', 'waveform.py')
BASE = 'https://ford-at-home.github.io/ourchants-data'
REPO = 'https://github.com/ford-at-home/ourchants-data'


def rec_ids(line):
    ids = set()
    for a, b in re.findall(r'r(\d{3}) to r(\d{3})', line):
        ids |= {f'r{n:03d}' for n in range(int(a), int(b) + 1)}
    ids |= set(re.findall(r'r\d{3}', line))
    return ids


def link_recs(md, rec_song):
    """r123 -> [r123](/songs/<slug>#r123), only in plain text, never inside an existing link."""
    def rec(m):
        r = m.group(0); return f'[{r}](/songs/{rec_song[r]}#{r})' if r in rec_song else r
    parts = re.split(r'(\[[^\]]*\]\([^)]*\))', md)
    return ''.join(p if i % 2 else re.sub(r'(?<![\w/#.-])r\d{3}(?![\w])', rec, p) for i, p in enumerate(parts))


def clean_md(md, page_song, rec_song=None):
    """Make a lineage or people page fit the site: site links, no private paths,
    no "Ours:" line (the page shows the recordings), recording ids as links."""
    md = re.sub(r'\s*·\s*\[Lookup report\]\([^)]*\)', '', md)
    md = '\n'.join(l for l in md.split('\n') if not l.startswith('Ours:'))
    md = re.sub(r'\n{3,}', '\n\n', md)
    md = re.sub(r'\]\(\.\./people/([a-z0-9-]+)\.md\)', r'](/people/\1)', md)
    md = re.sub(r'\]\(\.\./lineages/([a-z0-9-]+)\.md\)', lambda m: f'](/songs/{page_song.get(m[1], m[1])})', md)
    md = re.sub(r'\]\(([a-z0-9-]+)\.md\)', lambda m: f'](/songs/{page_song.get(m[1], m[1])})', md)
    if rec_song: md = link_recs(md, rec_song)
    return md.strip() + '\n'


ADMIN = re.compile(r'[^.;]*(old site|old-site|our site|file tag|tagged|filename|filed)[^.;]*[.;]?\s*', re.I)


def no_admin(text):
    """Drop sentences about how our own files and the old site labelled things: not about the music."""
    if not isinstance(text, str): return text
    text = re.sub(r'\s*\((old site|old-site)[^)]*\)', '', text, flags=re.I)
    return ADMIN.sub('', text).strip()


def parse_source(item):
    """'A [Title](url)' or 'B Sára Rain, *Book*, no. 3 (our copy)' -> a source, or None."""
    m = re.match(r'\s*([A-Z][0-9]?)\s+(.*)', item)
    if not m: return None
    key, rest = m.group(1), m.group(2).strip()
    rest = re.sub(r'\s*\(`[^`]*`[^)]*\)', '', rest)           # private file paths
    rest = re.sub(r'`[^`]*`,?\s*', '', rest)
    rest = re.sub(r'\s*\((?:our copy|our copies)\)', '', rest).strip()
    link = re.match(r'\[([^\]]+)\]\(([^)]+)\)\s*,?\s*(.*)', rest)
    if not link:
        return dict(key=key, title=rest, url=None, host=None, type='print', detail=None)
    title, url, detail = link.groups()
    if url.startswith('/'):
        return dict(key=key, title=title, url=url, host=None, type='internal', detail=detail or None)
    host = re.sub(r'^www\.', '', urlparse(url).netloc)
    kind = ('pdf' if url.lower().split('?')[0].endswith('.pdf') else
            'video' if any(h in host for h in ('youtube', 'youtu.be', 'vimeo')) else
            'store' if any(h in host for h in ('itunes', 'apple.com', 'amazon', 'bandcamp', 'discogs', 'spotify')) else 'page')
    return dict(key=key, title=title, url=url, host=host, type=kind, detail=detail or None)


def parse_history(md, rec_link):
    """A lineage page -> {in_short, story, evidence[], tables[], notes[], sources[]}. rec_link turns r123 into a link."""
    lines = md.split('\n')
    src_line = next((l for l in lines if l.startswith('Sources:')), '')
    sources = [s for s in (parse_source(x) for x in src_line[len('Sources:'):].split(' · ')) if s]
    keys = {s['key'] for s in sources}
    body = '\n'.join(l for l in lines if not l.startswith(('Sources:', 'Ours:', '# ')))
    in_short = next((l.split('**In short:**', 1)[1].strip() for l in lines if l.startswith('**In short:**')), None)
    story = re.search(r'## The story\n(.*?)(?=\n## |\Z)', body, re.S)
    story = story.group(1).strip() if story else ''
    ev = re.search(r'## The evidence\n(.*)', body, re.S)
    evidence, tables, notes, table = [], [], [], None
    for l in (ev.group(1).strip().split('\n') if ev else []):
        if l.startswith('|'):
            cells = [c.strip() for c in l.strip().strip('|').split('|')]
            if all(set(c) <= set('-: ') for c in cells): continue
            if table is None:
                table = dict(columns=cells, rows=[])
                (tables if cells[:1] != ['Layer'] else []).append(table)
                continue
            if table['columns'][:1] == ['Layer'] and len(cells) >= 4:
                topic, what, grade_raw, src = cells[0], ' | '.join(cells[1:-2]), cells[-2], cells[-1]
                m = re.match(r'\s*([1-5])\b[\s,;:]*(.*)', grade_raw)
                toks = [x.strip() for x in src.split(',') if x.strip()]
                evidence.append(dict(topic=topic, text=rec_link(what),
                                     grade=int(m.group(1)) if m else None,
                                     grade_note=(m.group(2).strip() or None) if m else (grade_raw or None),
                                     sources=[x for x in toks if x in keys],
                                     other_basis=', '.join(x for x in toks if x not in keys) or None))
            else:
                table['rows'].append([rec_link(c) for c in cells])
        else:
            table = None
            if l.strip():
                m = re.match(r'\*\*([^*]+?):?\*\*:?\s*(.*)', l.strip())
                notes.append(dict(label=m.group(1).strip().rstrip('.:') if m else None, text=rec_link(m.group(2) if m else l.strip())))
    return dict(in_short=rec_link(in_short) if in_short else None, story=rec_link(story),
                evidence=evidence, tables=tables, notes=notes, sources=sources)


def main(out, audio=False):
    A, S, R, C = chants.state()
    live = [c for c in C.values() if c['status'] != 'rejected']
    by = {}
    for c in live: by.setdefault(c['subject'], []).append(c)

    # lineage pages, mapped to songs through their "Ours:" line
    ldir = os.path.join(ROOT, 'docs/lineages'); pages = {}
    for f in sorted(os.listdir(ldir)):
        if not f.endswith('.md') or f == 'README.md': continue
        md = open(os.path.join(ldir, f), encoding='utf-8').read()
        ours = next((l for l in md.splitlines() if l.startswith('Ours:')), '')
        songs = {R[r]['song'] for r in rec_ids(ours) if r in R}
        if 's-' + f[:-3] in S: songs.add('s-' + f[:-3])
        pages[f[:-3]] = (md, songs)
    rec_song = {rid: r['song'][2:] for rid, r in R.items()}
    page_song = {}
    for name, (md, songs) in pages.items():
        # a page shared by several songs (a hymnal) links to its first song, which shows the same history
        page_song[name] = min(songs, key=lambda s: min((r for r in R if R[r]['song'] == s), default=s))[2:] if songs else name

    def val(c): return c['value']
    def first(cs, attr):
        xs = [c for c in cs if c['attribute'] == attr]
        return max(xs, key=lambda c: len(str(val(c))))['value'] if xs else None
    def many(cs, attr): return list(dict.fromkeys(str(val(c)) for c in cs if c['attribute'] == attr))
    def ev(c):
        out = []
        for e in c['evidence']:
            x = {k: e[k] for k in ('kind', 'ref', 'quote') if e.get(k) and not str(e.get(k)).startswith('source/')}
            if str(x.get('quote', '')).startswith('Our summary'): x['quote'] = no_admin(x['quote'])  # our words, not a source's
            out.append(x)
        return out

    songs = []
    for sid, s in S.items():
        cs = by.get(sid, [])
        recs = sorted((r for r in R.values() if r['song'] == sid), key=lambda r: r['id'])
        story = [parse_history(clean_md(md, page_song), lambda x: link_recs(x, rec_song)) for name, (md, ss) in pages.items() if sid in ss]
        lyr, chd = first(cs, 'text.lyrics'), first(cs, 'sound.chords')
        def plain(c): v = dict(val(c)); [v.__setitem__(k, no_admin(v[k])) for k in ('detail', 'sought') if v.get(k)]; return {k: x for k, x in v.items() if x not in ('', None)}
        credits = [dict(plain(c), status=c['status'], evidence=ev(c)) for c in cs
                   if c['attribute'] == 'history.credit' and 'old site' not in str(val(c).get('who', '')).lower()]
        years = [int(y) for c in credits for y in re.findall(r'\b(1[0-9]{3}|20[0-9]{2})\b', str(c.get('when') or ''))]
        songs.append(dict(
            id=sid, slug=sid[2:], title=s['title'],
            traditions=sorted({r['tradition'] for r in recs}),
            lyrics=lyr, chords=chd, sheet=sheet(lyr, chd, s['title']),
            languages=many(cs, 'text.language'),
            in_short=story[0]['in_short'] if story else None,
            earliest_year=min(years) if years else None,
            makers=sorted({c['who'] for c in credits if c['role'] in ('maker', 'receiver', 'translator', 'arranger')}),
            credits=credits,
            travels_as=[dict(val(c), status=c['status']) for c in cs if c['attribute'] == 'history.travels_as'],
            searches=[dict(plain(c), status=c['status']) for c in cs if c['attribute'] == 'history.search'],
            history=story[0] if story else None,
            recordings=[dict(id=r['id'], singer=r['singer'], tradition=r['tradition'], duration=round(r['duration']),
                             bytes=os.path.getsize(os.path.join(ROOT, r['file'])), format=os.path.splitext(r['file'])[1].lower()[1:],
                             performers=[str(val(c)) for c in by.get(r['id'], []) if c['attribute'] == 'performance.performer'],
                             published_on=[str(val(c)) for c in by.get(r['id'], []) if c['attribute'] == 'history.published_on'],
                             audio=f"{BASE}/audio/{r['id']}{os.path.splitext(r['file'])[1].lower()}") for r in recs],
        ))
    songs.sort(key=lambda x: x['title'].lower())

    pdir = os.path.join(ROOT, 'docs/people'); people = []
    for f in sorted(os.listdir(pdir)):
        if f.endswith('.md') and f != 'README.md':
            md = open(os.path.join(pdir, f), encoding='utf-8').read()
            people.append(dict(slug=f[:-3], name=md.splitlines()[0].lstrip('# ').strip(), markdown=clean_md(md, page_song)))

    site = dict(
        name='OurChants',
        purpose='Learn the songs sung in ceremony and circle, and see where each one came from.',
        attribution=('Recordings, lyrics and chords were gathered by Laurence, who founded ourchants.org, '
                     'from the singers and circles named on each song. Each recording is credited to its singer '
                     'as ourchants.org credited it. The song histories are new research, with their sources linked.'),
        grades={'1': 'documented', '2': 'practitioner', '3': 'scholar', '5': 'hypothesis'},
        ladder=[  # read bottom to top: 5 is the weakest kind of evidence, 1 the strongest
            dict(grade=5, name='hypothesis', meaning='Our own guess, stated as a guess. Worth testing, not worth repeating as fact.'),
            dict(grade=4, name='computed', meaning='Two tunes or texts measured as alike. Never counted as proof that one came from the other, so no credit here rests on it.'),
            dict(grade=3, name='scholar', meaning='A researcher\'s published account.'),
            dict(grade=2, name='practitioner', meaning='Someone inside the tradition says so: a singer, a teacher, or the maker in their own words.'),
            dict(grade=1, name='documented', meaning='A dated record says so: a book, a hymnal, an album, a published credit.'),
        ],
        sources_axis=dict(proposed='One source so far.', verified='Two independent sources agree.', disputed='Sources disagree.'),
        chords_note=('Chords come from the songbooks, one chord line for each sung line. Where the lines match, each chord sits over its line; '
                     'where it falls inside the line is spread evenly, not transcribed. Where the lines do not match, the progression is shown above the words.'),
        statuses={'verified': 'two independent sources agree', 'proposed': 'one source so far', 'disputed': 'sources disagree'},
        how_built=open(os.path.join(ROOT, 'docs/how-it-is-built.md'), encoding='utf-8').read(),
        site_code_repo=None,   # set when the Lovable project is connected to a public GitHub repository
        donate=None,           # the donation link: set when Ford's sponsor page exists
        funding=dict(goal_usd_per_year=30, covers='the domain name and hosting that keep this site online',
                     goes_to='Ford Prior, who keeps the site running'),  # Ford, 2026-12-19
        licenses=dict(code='MIT', research='CC BY 4.0', recordings='Not licensed by us: rights stay with the makers and singers credited on each song.'),
        repo=REPO, counts=dict(songs=len(songs), recordings=len(R), stories=sum(1 for s in songs if s['history'])),
    )

    glossary = json.load(open(os.path.join(ROOT, 'docs/glossary.json'), encoding='utf-8'))
    for g in glossary:
        g['match'] = [g['term']] + g.get('aliases', [])
    def terms_in(text):
        found = []
        for g in glossary:
            for w in g['match']:
                flags = 0 if w[:1].isupper() else re.I
                if re.search(r'(?<![\w])' + re.escape(w) + r'(?![\w])', text, flags): found.append(g['id']); break
        return found
    for s in songs:
        h = s['history']
        s['glossary'] = terms_in(json.dumps([h, s['credits']], ensure_ascii=False)) if h else []
    for p in people: p['glossary'] = terms_in(p['markdown'])

    os.makedirs(os.path.join(out, 'data'), exist_ok=True)
    waves = json.load(open(os.path.join(ROOT, 'data/waveforms.json')))  # tools/waveform.py, one outline per recording
    for name, obj in (('songs', songs), ('people', people), ('site', site), ('glossary', glossary), ('waveforms', waves)):
        with open(os.path.join(out, 'data', name + '.json'), 'w', encoding='utf-8') as h:
            json.dump(obj, h, ensure_ascii=False, indent=1)
    # the research itself, for anyone to read, check or reuse
    rdir = os.path.join(out, 'research')
    for sub_ in ('songs', 'people', 'tools'): os.makedirs(os.path.join(rdir, sub_), exist_ok=True)
    shutil.copyfile(os.path.join(ROOT, 'data/claims.jsonl'), os.path.join(rdir, 'claims.jsonl'))
    shutil.copyfile(os.path.join(ROOT, 'model/attributes.json'), os.path.join(rdir, 'attributes.json'))
    for d in ('data-model.md', 'glossary.json', 'how-it-is-built.md'):
        shutil.copyfile(os.path.join(ROOT, 'docs', d), os.path.join(rdir, d))
    for name in PUBLIC_TOOLS:
        shutil.copyfile(os.path.join(ROOT, 'tools', name), os.path.join(rdir, 'tools', name))
    for src, dst in (('docs/lineages', 'songs'), ('docs/people', 'people')):
        for f in os.listdir(os.path.join(ROOT, src)):
            if f.endswith('.md'):
                md = open(os.path.join(ROOT, src, f), encoding='utf-8').read()
                md = re.sub(r'\s*·\s*\[Lookup report\]\([^)]*\)', '', md)
                md = re.sub(r'\]\(\.\./lineages/', '](../songs/', md)
                open(os.path.join(rdir, dst, f), 'w', encoding='utf-8').write(md)
    if audio:
        os.makedirs(os.path.join(out, 'audio'), exist_ok=True)
        for r in R.values():
            dst = os.path.join(out, 'audio', r['id'] + os.path.splitext(r['file'])[1].lower())
            src = os.path.join(ROOT, r['file'])
            if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(src): shutil.copyfile(src, dst)
    print(f"{len(songs)} songs, {len(R)} recordings, {site['counts']['stories']} with stories, {len(people)} people -> {out}")


if __name__ == '__main__':
    main(sys.argv[1], '--audio' in sys.argv)
