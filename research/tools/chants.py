#!/usr/bin/env python3
"""Record, check and report facts about the songs. Standard library only.

  find WORDS                      look up song and recording ids
  show ID                         everything known about a song or recording, with the song's lineage by layer
  attrs [WORD]                    attributes, their value shape, and what can confirm them
  propose ID ATTR VALUE ...       add a claim (VALUE is JSON for object attributes)
  verify CLAIM ...                confirm a claim with independent evidence
  dispute CLAIM --by --reason     sources disagree
  reject CLAIM --by --reason      the claim is wrong
  status [--write]                coverage; --write refreshes docs/status.md
  check                           validate all data files
  export OUT.json                 verified facts only, for the front end

Evidence flags: --kind --ref --quote (document, listening, oral) --person (listening, oral)
                --method (measurement: tool, version, settings) --basis (measurement: what it is computed from)"""
import argparse, collections, datetime, fcntl, json, os, re, sys, unicodedata
ROOT = os.environ.get('CHANTS_ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *x: os.path.join(ROOT, *x)
def load(f):
    with open(P(f), encoding='utf-8') as h: return json.load(h)
# What a measurement is computed from. Two methods with the same basis share the same errors, so they cannot confirm each other.
BASES = ['onset envelope', 'pitch track', 'spectrum', 'waveform', 'loudness', 'hand-marked times']
KINDS = {'measurement': ['method', 'basis'], 'listening': ['person', 'quote'], 'document': ['ref', 'quote'], 'oral': ['person', 'quote'],
         'site-note': ['ref'], 'file-tag': ['ref'], 'machine-transcript': ['ref']}
CONFIRMING = {'measurement', 'listening', 'document', 'oral'}
NOT_PEOPLE = re.compile(r'\b(claude|agent|assistant|model|gpt|ai|page|citizen|whisper|sonnet|opus|haiku|fable|someone|anon\w*|unknown)\b', re.I)
class Bad(Exception): pass
class Claims(dict):
    def __init__(self): super().__init__(); self.index = {}
def need(c, m):
    if not c: raise Bad(m)
def fold(s): return unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower()
def attrs(): return {x['key']: x for x in load('model/attributes.json')}
def is_num(v): return isinstance(v, (int, float)) and not isinstance(v, bool)
def check_scalar(t, v, where):
    if t == 'number': need(is_num(v), f'{where} must be a number')
    elif t == 'numbers': need(isinstance(v, list) and v and all(map(is_num, v)), f'{where} must be a list of numbers')
    elif t == 'grade':
        need(v != 4, f'{where}: grade 4 (computed similarity) is never proof of descent; record it as history.related_song or history.tune_family with measurement evidence')
        need(v in (1, 2, 3, 5) and not isinstance(v, bool), f'{where} must be the number 1, 2, 3 or 5')
    elif '|' in t: need(v in t.split('|'), f"{where} must be one of: {', '.join(t.split('|'))}")
    else: need(isinstance(v, str) and v.strip(), f'{where} must be text')
def check_value(a, v):
    t, k = a['type'], a['key']
    if t == 'object':
        need(isinstance(v, dict), f"{k} needs JSON with: {', '.join(a['fields'])}")
        for f, ft in a['fields'].items():
            if f not in v: need(ft.endswith('?'), f'{k} is missing "{f}"')
            else: check_scalar(ft.rstrip('?'), v[f], f'{k}.{f}')
        need(not set(v) - set(a['fields']), f"{k} has no field {sorted(set(v) - set(a['fields']))}; it has {list(a['fields'])}")
    elif t == 'enum': need(v in a['vocab'], f"{k} must be one of: {', '.join(a['vocab'])}")
    elif t == 'date':
        need(isinstance(v, str) and re.fullmatch(r'\d{4}(-\d\d(-\d\d)?)?', v), f'{k} must be YYYY, YYYY-MM or YYYY-MM-DD')
    elif t == 'series':
        need(isinstance(v, str) and v.startswith('data/series/') and '..' not in v and os.path.isfile(P(v)), f'{k} must name an existing CSV in data/series/')
        need(open(P(v)).readline().strip() == 'seconds,bpm', f'{v} must start with the header seconds,bpm')
    else: need(isinstance(v, str) and v.strip(), f'{k} must be text')
def check_evidence(e):
    need(e.get('kind') in KINDS, f"evidence kind must be one of: {', '.join(KINDS)}")
    for f in KINDS[e['kind']]: need((e.get(f) or '').strip(), f"{e['kind']} evidence needs --{f}")
    if e['kind'] == 'measurement': need(e['basis'] in BASES, f"--basis must be one of: {', '.join(BASES)}")
    if e['kind'] in ('listening', 'oral'):
        need(not NOT_PEOPLE.search(e['person']), 'listening and oral evidence come from a named person. Software cannot hear: use measurement.')
def same_source(a, b):
    if a['kind'] != b['kind']: return False
    f = {'measurement': 'basis', 'listening': 'person', 'oral': 'person'}.get(a['kind'], 'ref')
    return fold(a.get(f, '')).strip() == fold(b.get(f, '')).strip()
def check_confirm(a, c, e):
    check_evidence(e)
    need(e['kind'] in CONFIRMING, f"{e['kind']} can start a claim but cannot confirm one")
    need(e['kind'] in a['confirm'], f"{a['key']} can only be confirmed by: {', '.join(a['confirm'])}")
    need(not any(same_source(x, e) for x in c['evidence']), 'this is the same source (or the same --basis) the claim already rests on; confirmation must be independent')
def subjects():
    return {x['id']: x for x in load('data/songs.json')}, {x['id']: x for x in load('data/recordings.json')}
def events():
    f = P('data/claims.jsonl')
    if not os.path.exists(f): return []
    with open(f, encoding='utf-8') as h: return [json.loads(l) for l in h if l.strip()]
def apply(ev, A, S, R, C):
    """Apply one event to the claims C, refusing anything the model does not allow."""
    op = ev.get('op'); need((ev.get('by') or '').strip(), 'say who with --by'); need(ev.get('at'), 'missing time')
    if op == 'propose':
        need(ev['claim'] not in C, f"duplicate claim id {ev['claim']}")
        a = A.get(ev['attribute']); need(a, f"no attribute {ev['attribute']}; see: chants.py attrs")
        sub = (S if a['level'] == 'song' else R).get(ev['subject'])
        need(sub, f"{a['key']} describes a {a['level']}; {ev['subject']} is not one")
        check_value(a, ev['value']); check_evidence(ev['evidence'])
        s, e = ev.get('start'), ev.get('end')
        if s is not None or e is not None:
            need(a['timed'], f"{a['key']} does not take times")
            need(is_num(s) and s >= 0 and (e is None or is_num(e) and e > s) and max(s, e or 0) <= sub['duration'] + 1, f"times must run forward inside the recording (0 to {sub['duration']:.0f} s)")
        key = json.dumps([ev['subject'], ev['attribute'], ev['value'], s, e], sort_keys=True); seen = C.index.get(key)
        need(not seen or C[seen]['status'] == 'rejected', f"already claimed as {seen}; add evidence with verify")
        C.index[key] = ev['claim']
        C[ev['claim']] = dict(claim=ev['claim'], subject=ev['subject'], attribute=ev['attribute'], value=ev['value'], start=s, end=e,
                              status='proposed', evidence=[ev['evidence']], note=ev.get('note'), by=ev['by'], at=ev['at'])
        return
    c = C.get(ev.get('claim')); need(c, f"no claim {ev.get('claim')}")
    if op == 'verify':
        need(c['status'] in ('proposed', 'disputed'), f"{c['claim']} is already {c['status']}")
        a = A[c['attribute']]; check_confirm(a, c, ev['evidence'])
        if not a['many']:
            o = [x for x in C.values() if x['status'] == 'verified' and (x['subject'], x['attribute']) == (c['subject'], c['attribute'])]
            need(not o, f"{o[0]['claim'] if o else ''} is already verified for this and only one value is allowed; dispute or reject it first")
        c['evidence'].append(ev['evidence']); c['status'] = 'verified'
    elif op in ('dispute', 'reject'):
        need((ev.get('reason') or '').strip(), 'give a --reason'); need(c['status'] != 'rejected', f"{c['claim']} is already rejected")
        c['status'] = 'disputed' if op == 'dispute' else 'rejected'; c['reason'] = ev['reason']
    else: raise Bad(f'unknown operation {op}')
def state():
    A = attrs(); S, R = subjects(); C = Claims()
    for n, ev in enumerate(events(), 1):
        try: apply(ev, A, S, R, C)
        except (Bad, KeyError) as x: raise Bad(f'data/claims.jsonl line {n}: {x}')
    return A, S, R, C
def record(evs):
    """Validate events against current state, then append them. All or none."""
    with open(P('data/.lock'), 'w') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        A, S, R, C = state(); n = max([int(k[1:]) for k in C] or [0]); at = datetime.datetime.now().astimezone().isoformat(timespec='seconds')
        for ev in evs:
            ev['at'] = at
            if ev['op'] == 'propose': n += 1; ev['claim'] = f'c{n:05d}'
            apply(ev, A, S, R, C)
        with open(P('data/claims.jsonl'), 'a', encoding='utf-8') as f:
            f.write(''.join(json.dumps({k: v for k, v in ev.items() if v is not None}, ensure_ascii=False) + '\n' for ev in evs))
    return [ev['claim'] for ev in evs]
def ev_from(o): return {k: getattr(o, k) for k in ('kind', 'ref', 'quote', 'person', 'method', 'basis') if getattr(o, k, None)}
def parse_value(a, s):
    if a and a['type'] == 'object':
        try: return json.loads(s)
        except ValueError: raise Bad(f"{a['key']} needs JSON, for example {json.dumps({k: t for k, t in a['fields'].items()})}")
    return s
def line(c):
    v = c['value'] if isinstance(c['value'], str) else json.dumps(c['value'], ensure_ascii=False)
    v = re.sub(r'\s+', ' ', v); t = '' if c['start'] is None else f" [{c['start']:g}-{c['end'] if c['end'] is not None else ''}s]"
    return f"  {c['claim']} {c['status']:9} {c['attribute']}{t}: {v[:160]}{'...' if len(v) > 160 else ''}  ({', '.join(e['kind'] for e in c['evidence'])})"
LINEAGE = ('history.travels_as', 'history.credit', 'history.change', 'history.search')
LAYERS = ['words', 'melody', 'style', 'ceremony use', 'chain']
def lineage_text(cs):
    """A song's lineage claims grouped by layer. An empty layer reads "not yet looked"; a search claim says what was looked for."""
    cs = sorted((c for c in cs if c['attribute'] in LINEAGE), key=lambda c: LINEAGE.index(c['attribute']))
    if not cs: return []
    def say(c):
        v = c['value']; part = f"[{v['part']}] " if v.get('part') else ''; a = c['attribute']
        if a == 'history.travels_as': t = f"travels as \"{v['label']}\": " + ('no evidence either way' if v['supported'] == 'unknown' else f"evidence says {v['supported']}")
        elif a == 'history.credit':
            t = f"{v['role']}: {v['who']}" + (f", {v['when']}" if v.get('when') else '') + f", grade {v['grade']}" + (f" ({v['detail']})" if v.get('detail') else '')
            t += f"; credit kept: {v['credit_kept']}" if v.get('credit_kept') else ''
        elif a == 'history.change': t = f"changed: {v['change']}, grade {v['grade']}" + (f", by {v['by']}" if v.get('by') else '')
        else: t = ('looked, not found' if v['result'] == 'not found' else 'ruled out') + f": {v['sought']} ({v['detail']})"
        why = f": {c['reason']}" if c.get('reason') else ''
        return f"    {part}{re.sub(r'\s+', ' ', t)}  -- {c['claim']} {c['status']}{why}, {', '.join(e['kind'] for e in c['evidence'])}"
    o = ['lineage (grade 1 documented, 2 practitioner, 3 scholar, 5 hypothesis; 4 is never descent)']
    whole = [say(c) for c in cs if not c['value'].get('layer')]
    if whole: o += ['  whole song'] + whole
    for l in LAYERS: o += [f'  {l}'] + ([say(c) for c in cs if c['value'].get('layer') == l] or ['    not yet looked'])
    return o
def status_text(A, S, R, C):
    live = [c for c in C.values() if c['status'] != 'rejected']; by = collections.Counter(c['status'] for c in C.values())
    o = ['# Coverage', '', '<!-- Generated by: python3 tools/chants.py status --write -->', '',
         f"{len(R)} recordings of {len(S)} songs. Claims: " + ', '.join(f'{by[k]} {k}' for k in ('verified', 'proposed', 'disputed', 'rejected')) + '.', '',
         'Counts are songs or recordings with at least one claim.', '', '| Attribute | About | Verified | Proposed or disputed only | Empty |', '|---|---|---|---|---|']
    for k, a in A.items():
        tot = len(S if a['level'] == 'song' else R); ve = {c['subject'] for c in live if c['attribute'] == k and c['status'] == 'verified'}
        an = {c['subject'] for c in live if c['attribute'] == k}; o.append(f"| `{k}` | {a['level']} | {len(ve)} | {len(an - ve)} | {tot - len(an)} |")
    return '\n'.join(o) + '\n'
def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest='cmd', required=True)
    x = s.add_parser('find'); x.add_argument('words', nargs='+')
    x = s.add_parser('show'); x.add_argument('id'); x = s.add_parser('attrs'); x.add_argument('word', nargs='?', default='')
    def evid(x):
        x.add_argument('--kind', required=True, choices=KINDS)
        for f in ('ref', 'quote', 'person', 'method'): x.add_argument('--' + f)
        x.add_argument('--basis', choices=BASES)
    x = s.add_parser('propose'); [x.add_argument(f) for f in ('id', 'attribute', 'value')]; evid(x); x.add_argument('--by', required=True); x.add_argument('--start', type=float); x.add_argument('--end', type=float); x.add_argument('--note')
    x = s.add_parser('verify'); x.add_argument('claim'); evid(x); x.add_argument('--by', required=True)
    for c in ('dispute', 'reject'): x = s.add_parser(c); x.add_argument('claim'); x.add_argument('--by', required=True); x.add_argument('--reason', required=True)
    x = s.add_parser('status'); x.add_argument('--write', action='store_true'); s.add_parser('check'); x = s.add_parser('export'); x.add_argument('out')
    o = p.parse_args(argv)
    if o.cmd == 'propose':
        print(record([dict(op='propose', subject=o.id, attribute=o.attribute, value=parse_value(attrs().get(o.attribute), o.value), start=o.start, end=o.end, evidence=ev_from(o), note=o.note, by=o.by)])[0], 'proposed'); return
    if o.cmd == 'verify': print(record([dict(op='verify', claim=o.claim, evidence=ev_from(o), by=o.by)])[0], 'verified'); return
    if o.cmd in ('dispute', 'reject'): print(record([dict(op=o.cmd, claim=o.claim, reason=o.reason, by=o.by)])[0], {'dispute': 'disputed', 'reject': 'rejected'}[o.cmd]); return
    if o.cmd == 'attrs':
        for k, a in attrs().items():
            if o.word in k or o.word in fold(a['what']):
                print(f"{k}  [{a['level']}{', several' if a['many'] else ''}{', timed' if a['timed'] else ''}]\n    {a['what']}\n    value: {json.dumps(a['fields']) if a['fields'] else ' / '.join(a['vocab']) or a['type']}\n    confirmed by: {', '.join(a['confirm'])}")
        return
    A, S, R, C = state()
    if o.cmd == 'find':
        w = [fold(t) for t in o.words]
        for x in list(S.values()) + list(R.values()):
            if all(t in fold(' '.join(map(str, (x['id'], x['title'], x.get('singer', ''), x.get('tradition', ''), x.get('song', ''))))) for t in w):
                print(x['id'], '|', x['title'], '|', x.get('singer') or f"song, {sum(r['song'] == x['id'] for r in R.values())} recording(s)", '|', x.get('tradition', ''))
    elif o.cmd == 'show':
        x = S.get(o.id) or R.get(o.id); need(x, f'no song or recording {o.id}; try find'); print(json.dumps(x, ensure_ascii=False, indent=1))
        ids = [o.id] + ([x['song']] if 'song' in x else [])
        for i in ids:
            print(f'\n{i}'); [print(line(c)) for c in C.values() if c['subject'] == i and c['attribute'] not in LINEAGE]
        lin = lineage_text([c for c in C.values() if c['subject'] == ids[-1]])
        if lin: print('', *lin, sep='\n')
        if o.id in S: print('\nrecordings:', *(f"\n  {r['id']} {r['singer']} ({r['duration']:.0f}s)" for r in R.values() if r['song'] == o.id))
    elif o.cmd == 'status':
        t = status_text(A, S, R, C)
        if o.write: open(P('docs/status.md'), 'w').write(t); print('docs/status.md written')
        else: print(t)
    elif o.cmd == 'check':
        bad = []
        for r in R.values():
            if r['song'] not in S: bad.append(f"{r['id']}: no song {r['song']}")
            for f in ('file', 'original'):
                if not os.path.isfile(P(r[f])): bad.append(f"{r['id']}: missing {r[f]}")
        for i in S:
            if not any(r['song'] == i for r in R.values()): bad.append(f'{i}: no recordings')
        if len(S) != len(load('data/songs.json')) or len(R) != len(load('data/recordings.json')): bad.append('duplicate ids')
        need(not bad, '\n'.join(bad)); print(f'ok: {len(S)} songs, {len(R)} recordings, {len(C)} claims')
    elif o.cmd == 'export':
        V = collections.defaultdict(lambda: collections.defaultdict(list))
        for c in C.values():
            if c['status'] == 'verified': V[c['subject']][c['attribute']].append({k: c[k] for k in ('value', 'start', 'end', 'evidence') if c[k] is not None})
        pub = {r for r in R if any(v['value'] in ('yes', 'yes, with conditions') for v in V[r]['rights.may_publish'])}
        out = dict(made=datetime.date.today().isoformat(), songs=[dict(id=i, unverified_title=x['title'], facts=V[i]) for i, x in S.items()],
                   recordings=[dict(id=i, song=x['song'], unverified_labels={k: x[k] for k in ('title', 'singer', 'tradition')}, duration=x['duration'],
                                    audio=x['file'] if i in pub else None, facts={k: v for k, v in V[i].items() if v}) for i, x in R.items()])
        json.dump(out, open(o.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print(f'{o.out}: {sum(len(v) for x in V.values() for v in x.values())} verified facts; {len(pub)} recordings cleared to publish')
if __name__ == '__main__':
    try: main()
    except Bad as x: sys.exit(f'REFUSED: {x}')
