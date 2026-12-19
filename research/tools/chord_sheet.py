"""Pair a song's chord lines with its lyric lines, the way a lead sheet shows them.

The old site kept chords and words in separate fields: one chord line per sung
line, stanzas separated by blank lines. Nothing records which syllable a chord
falls on. So this pairs lines only when the counts match, and within a line it
spreads the chords evenly over the words, starting on the first word. The
result says so (`placement`), and the site must say so too.

    sheet(lyrics, chords) -> dict or None
"""
import re, unicodedata

CAPO = re.compile(r'\(?\s*capo\s+([ivx\d]+)(?:st|nd|rd|th)?\s*\)?', re.I)


def fold(s): return re.sub(r'\W', '', unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()).lower()


def blocks(text):
    out, cur = [], []
    for l in text.split('\n'):
        if l.strip(): cur.append(l.rstrip())
        elif cur: out.append(cur); cur = []
    if cur: out.append(cur)
    return out


def place(text, chords):
    """Spread chords over the words of one line. Returns [{chord, text}] segments."""
    words = re.findall(r'\S+\s*', text.lstrip())
    if not chords: return [dict(chord=None, text=text)]
    if not words: return [dict(chord=' '.join(chords), text='')]
    n, k = len(words), len(chords)
    if k > n:  # more chords than words: stack the extras on the last word
        chords = chords[:n - 1] + [' '.join(chords[n - 1:])]; k = n
    at = [round(i * n / k) for i in range(k)]
    segs = []
    for i, start in enumerate(at):
        end = at[i + 1] if i + 1 < k else n
        segs.append(dict(chord=chords[i], text=''.join(words[start:end])))
    if at[0] > 0: segs.insert(0, dict(chord=None, text=''.join(words[:at[0]])))
    return segs


DIRECTION = re.compile(r'\s*\(((?:repeat|x\s*\d|\d\s*x|bis|chorus|refrain)[^)]*)\)\s*$', re.I)


def split_direction(text):
    """'Heya ho   (repeat)' -> ('Heya ho', 'repeat')"""
    m = DIRECTION.search(text)
    return (text[:m.start()].rstrip(), m.group(1).strip()) if m else (text.rstrip(), None)


def pair_line(text, chord_line):
    """One sung line and its chord line -> {segments, direction}. Splits on ';' when both sides agree."""
    text, direction = split_direction(text.replace('\t', ' '))
    tparts, cparts = text.split(';'), chord_line.split(';')
    if len(tparts) == len(cparts) > 1:
        segs = []
        for i, (tp, cp) in enumerate(zip(tparts, cparts)):
            tp = tp.strip() + ('; ' if i < len(tparts) - 1 else '')
            segs += place(tp, cp.split())
    else:
        segs = place(text, chord_line.replace(';', ' ').split())
    return dict(segments=segs, direction=direction)


def plain_line(text):
    text, direction = split_direction(text.replace('\t', ' '))
    return dict(segments=[dict(chord=None, text=text.strip())], direction=direction)


def kind(line):
    """'note' for a translation or gloss, 'direction' for an instruction such as (Chorus), else 'sung'."""
    s = line.strip()
    if s.startswith('[') and s.endswith(']'): return 'note'
    if s.startswith('(') and s.endswith(')'):
        return 'note' if ('=' in s or len(s) > 60) else 'direction'
    return 'sung'


def sheet(lyrics, chords, title=None):
    """Lead sheet for one song, or None when it has no chords. See the module note."""
    if not lyrics or not chords: return None
    lyrics = lyrics.strip()
    if title:  # drop a first line that only repeats the title
        first = lyrics.split('\n')[0]
        if fold(first) == fold(title): lyrics = lyrics[len(first):].strip()
    capo = None
    m = CAPO.search(chords)
    if m: capo = m.group(1).upper(); chords = CAPO.sub('', chords)
    stanzas = [[(kind(l), l) for l in b] for b in blocks(lyrics)]
    notes = [l.strip() for st in stanzas for k, l in st if k == 'note']
    stanzas = [[(k, l) for k, l in st if k != 'note'] for st in stanzas]
    stanzas = [st for st in stanzas if st]
    sung = [[l for k, l in st if k == 'sung'] for st in stanzas]
    cb = [[l.strip() for l in b] for b in blocks(chords)]
    cb = [b for b in cb if b]
    flat_s = [l for s in sung for l in s]; flat_c = [l for b in cb for l in b]
    if not flat_s or not flat_c:
        return dict(capo=capo, placement=None, progression=[c.strip() for c in flat_c], notes=notes)

    chunks = [s for s in sung if s]
    if len(cb) == len(chunks) and all(len(a) == len(b) for a, b in zip(cb, chunks)):
        it = iter(cb); per = [next(it) if s else [] for s in sung]; how = 'by stanza and line'
    elif len(flat_c) == len(flat_s):
        it = iter(flat_c); per = [[next(it) for _ in s] for s in sung]; how = 'by line'
    elif len(cb) == 1 and all(len(s) == len(cb[0]) for s in chunks):
        per = [cb[0] if s else [] for s in sung]; how = 'by line, repeating for each stanza'
    elif len(cb) < len(chunks) and all(len(a) == len(b) for a, b in zip(cb, chunks)) and sum(len(b) for b in cb) * 2 >= len(flat_s):
        per, i = [], 0
        for s in sung:
            if not s: per.append([]); continue
            c = cb[i] if i < len(cb) else next((b for b in reversed(cb) if len(b) == len(s)), None)
            per.append(c or [None] * len(s)); i += 1
        how = 'by stanza and line; later stanzas reuse a pattern of the same length'
    else:
        return dict(capo=capo, placement=None, progression=[c.strip() for c in flat_c], notes=notes)

    if any(c and len(c.replace(';', ' ').split()) > 8 for chs in per for c in chs):  # a run-on line: placement would mean nothing
        return dict(capo=capo, placement=None, progression=[c.strip() for c in flat_c], notes=notes)
    out = []
    for st, chs in zip(stanzas, per):
        it = iter(chs); lines = []
        for k, l in st:
            if k == 'direction': lines.append(dict(segments=[], direction=l.strip()[1:-1].strip()))
            else:
                c = next(it, None)
                lines.append(pair_line(l, c) if c else plain_line(l))
        out.append(lines)
    return dict(capo=capo, placement=how, stanzas=out, notes=notes)


if __name__ == '__main__':
    import json, sys
    S = json.load(open(sys.argv[1]))
    from collections import Counter
    c = Counter()
    for s in S:
        sh = sheet(s.get('lyrics'), s.get('chords'), s.get('title'))
        c[sh['placement'] if sh else 'no chords'] += 1
    for k, v in c.most_common(): print(v, k)
