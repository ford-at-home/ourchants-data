"""python3 tools/test_chants.py   Runs on a temporary copy of the data; never touches the real claims."""
import io, json, os, shutil, sys, tempfile, unittest, contextlib
sys.path.insert(0, os.path.dirname(__file__)); import chants as c
REAL = c.ROOT
class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); c.ROOT = self.d
        for f in ('data', 'model'): shutil.copytree(os.path.join(REAL, f), os.path.join(self.d, f))
        open(self.d + '/data/claims.jsonl', 'w').close()
    def tearDown(self): shutil.rmtree(self.d); c.ROOT = REAL
    def run_(self, *a):
        o = io.StringIO()
        with contextlib.redirect_stdout(o): c.main(list(a))
        return o.getvalue()
    def no(self, why, *a):
        before = open(self.d + '/data/claims.jsonl').read()
        with self.assertRaises(c.Bad) as x: self.run_(*a)
        self.assertIn(why, str(x.exception)); self.assertEqual(before, open(self.d + '/data/claims.jsonl').read())
    TEMPO = ('r069', 'sound.tempo', '{"median_bpm": 80}', '--kind', 'measurement', '--method', 'A', '--basis', 'onset envelope', '--by', 'x')
    def test_second_method_confirms(self):
        self.run_('propose', *self.TEMPO); self.no('same source', 'verify', 'c00001', '--kind', 'measurement', '--method', 'a reworded method', '--basis', 'onset envelope', '--by', 'x')
        self.assertIn('verified', self.run_('verify', 'c00001', '--kind', 'measurement', '--method', 'B', '--basis', 'loudness', '--by', 'x'))
        self.run_('propose', 'r069', 'sound.tempo', '{"median_bpm": 160}', '--kind', 'measurement', '--method', 'C', '--basis', 'onset envelope', '--by', 'x')
        self.no('only one value', 'verify', 'c00002', '--kind', 'measurement', '--method', 'D', '--basis', 'loudness', '--by', 'x')
    def test_software_cannot_listen(self):
        for who in ('Claude', 'the agent', 'Whisper'): self.no('cannot hear', 'propose', 'r069', 'sound.texture', 'solo', '--kind', 'listening', '--person', who, '--quote', 'q', '--by', 'x')
    def test_old_site_cannot_confirm(self):
        self.run_('propose', 'r069', 'performance.performer', 'Z', '--kind', 'file-tag', '--ref', 'f', '--by', 'x')
        self.no('cannot confirm', 'verify', 'c00001', '--kind', 'site-note', '--ref', 'n', '--by', 'x')
    def test_texture_needs_ears(self):
        self.run_('propose', 'r069', 'sound.texture', 'solo', '--kind', 'measurement', '--method', 'A', '--basis', 'onset envelope', '--by', 'x')
        self.no('only be confirmed by', 'verify', 'c00001', '--kind', 'measurement', '--method', 'B', '--basis', 'loudness', '--by', 'x')
    def test_document_needs_quote(self): self.no('--quote', 'propose', 's-llamando-la-mareacion', 'history.region', 'Peru', '--kind', 'document', '--ref', 'u', '--by', 'x')
    def test_shapes(self):
        m = ('--kind', 'measurement', '--method', 'A', '--basis', 'onset envelope', '--by', 'x')
        self.no('missing', 'propose', 'r069', 'sound.tempo_change', '{"direction": "faster"}', *m)
        self.no('no field', 'propose', 'r069', 'sound.tempo', '{"median_bpm": 80, "zz": 1}', *m)
        self.no('one of', 'propose', 'r069', 'sound.meter', 'waltz', *m); self.no('describes a recording', 'propose', 's-fiesta', 'sound.meter', 'free', *m)
        self.no('inside the recording', 'propose', 'r069', 'sound.meter', 'free', *m, '--start', '5', '--end', '9999')
        self.no('does not take times', 'propose', 'r069', 'sound.tempo', '{"median_bpm": 80}', *m, '--start', '5')
        self.no('existing CSV', 'propose', 'r069', 'sound.tempo_curve', 'data/series/none.csv', *m)
    def test_dispute_then_verify_and_reject(self):
        self.run_('propose', *self.TEMPO); self.no('already claimed', 'propose', *self.TEMPO)
        self.run_('dispute', 'c00001', '--by', 'x', '--reason', 'r'); self.run_('reject', 'c00001', '--by', 'x', '--reason', 'r')
        self.no('already rejected', 'verify', 'c00001', '--kind', 'measurement', '--method', 'B', '--basis', 'loudness', '--by', 'x'); self.run_('propose', *self.TEMPO)
    def test_export_only_verified(self):
        self.run_('propose', *self.TEMPO); f = self.d + '/o.json'; self.run_('export', f); r = [x for x in json.load(open(f))['recordings'] if x['id'] == 'r069'][0]
        self.assertEqual((r['facts'], r['audio']), ({}, None))
        self.run_('verify', 'c00001', '--kind', 'measurement', '--method', 'B', '--basis', 'loudness', '--by', 'x'); self.run_('export', f)
        r = [x for x in json.load(open(f))['recordings'] if x['id'] == 'r069'][0]; self.assertEqual(r['facts']['sound.tempo'][0]['value'], {'median_bpm': 80})
    # LINEAGE (2026-12-16): layers, parts, grades, roles, labels, changes, searches
    S = 's-poncho-de-colores'
    D = ('--kind', 'document', '--ref', 'https://example.org/a', '--quote', 'q', '--by', 'x')
    def cr(self, **v):
        base = dict(who='Héctor Torres Becerra', role='maker', layer='words', grade=1); base.update(v); return json.dumps(base, ensure_ascii=False)
    def test_existing_claims_still_load(self):
        shutil.copy(os.path.join(REAL, 'data/claims.jsonl'), self.d + '/data/claims.jsonl'); self.assertIn('Coverage', self.run_('status'))  # every real claim replays under the current model
    def test_credit_shape(self):
        self.run_('propose', self.S, 'history.credit', self.cr(part='chorus', when='1966', detail='credited on two releases'), *self.D)
        self.no('history.credit.grade', 'propose', self.S, 'history.credit', self.cr(grade=6), *self.D)
        self.no('history.credit.grade', 'propose', self.S, 'history.credit', self.cr(grade='1'), *self.D)
        self.no('history.credit.role must be one of', 'propose', self.S, 'history.credit', self.cr(role='composer'), *self.D)
        self.no('history.credit.layer must be one of', 'propose', self.S, 'history.credit', self.cr(layer='lyrics'), *self.D)
        self.no('describes a song', 'propose', 'r082', 'history.credit', self.cr(), *self.D)
    def test_grade_4_is_never_descent(self):
        self.no('never proof of descent', 'propose', self.S, 'history.credit', self.cr(layer='melody', grade=4), *self.D)
        self.no('never proof of descent', 'propose', self.S, 'history.change', '{"layer": "melody", "change": "c", "grade": 4}', *self.D)
        self.run_('propose', self.S, 'history.credit', self.cr(), *self.D)
        self.no('only be confirmed by', 'verify', 'c00001', '--kind', 'measurement', '--method', 'B', '--basis', 'pitch track', '--by', 'x')
    def test_rival_credits_stand_side_by_side(self):
        self.run_('propose', self.S, 'history.credit', self.cr(who='A'), *self.D)
        self.run_('propose', self.S, 'history.credit', self.cr(who='B', grade=5), '--kind', 'site-note', '--ref', 'n', '--by', 'x')
        self.run_('verify', 'c00001', '--kind', 'oral', '--person', 'Ford Prior', '--quote', 'q', '--by', 'x')
        self.run_('verify', 'c00002', '--kind', 'document', '--ref', 'u', '--quote', 'q', '--by', 'x')
        out = self.run_('show', self.S); self.assertIn('maker: A', out); self.assertIn('maker: B', out)
    def test_label_change_search_shapes(self):
        self.run_('propose', self.S, 'history.travels_as', '{"label": "icaro", "supported": "no"}', *self.D)
        self.no('supported must be one of', 'propose', self.S, 'history.travels_as', '{"label": "icaro", "supported": "false"}', *self.D)
        self.run_('propose', self.S, 'history.change', '{"layer": "words", "part": "chorus", "change": "misheard duro as dura", "grade": 1}', *self.D)
        self.run_('propose', self.S, 'history.search', '{"sought": "who brought it into ceremony", "result": "not found", "detail": "streaming credits, obituary", "layer": "chain"}', *self.D)
        self.no('result must be one of', 'propose', self.S, 'history.search', '{"sought": "s", "result": "unknown", "detail": "d"}', *self.D)
        self.no('missing "detail"', 'propose', self.S, 'history.search', '{"sought": "s", "result": "ruled out"}', *self.D)
    def test_show_lineage(self):
        self.assertNotIn('lineage', self.run_('show', self.S))
        self.run_('propose', self.S, 'history.travels_as', '{"label": "icaro", "supported": "no"}', *self.D)
        self.run_('propose', self.S, 'history.credit', self.cr(part='chorus', when='1966'), *self.D)
        self.run_('propose', self.S, 'history.credit', self.cr(who='unnamed carrier', role='carrier', layer='chain', grade=5, credit_kept='no'), *self.D)
        self.run_('propose', self.S, 'history.change', '{"layer": "words", "part": "chorus", "change": "misheard duro as dura", "grade": 1}', *self.D)
        self.run_('propose', self.S, 'history.search', '{"sought": "who sang it first in ceremony", "result": "not found", "detail": "d1", "layer": "ceremony use"}', *self.D)
        self.run_('propose', self.S, 'history.search', '{"sought": "Robert Gass as maker", "result": "ruled out", "detail": "his CD says traditional"}', *self.D)
        out = self.run_('show', self.S); lin = out[out.index('lineage'):]
        for s in ('travels as "icaro": evidence says no', 'words', '[chorus] maker: Héctor Torres Becerra, 1966, grade 1', 'credit kept: no',
                  '[chorus] changed: misheard duro as dura, grade 1', 'looked, not found: who sang it first in ceremony (d1)',
                  'ruled out: Robert Gass as maker (his CD says traditional)', 'melody\n    not yet looked', 'style\n    not yet looked'):
            self.assertIn(s, lin)
        self.assertNotIn('history.credit', out)  # lineage claims are shown once, in the lineage block
        self.assertIn('lineage', self.run_('show', 'r082'))  # a recording shows its song's lineage
if __name__ == '__main__': unittest.main()
