"""Tests for chord_sheet: pairing must never invent placements or lose words."""
import unittest
from chord_sheet import sheet


def text(sh): return ''.join(g['text'] for st in sh['stanzas'] for l in st for g in l['segments'])


class T(unittest.TestCase):
    def test_pairs_line_by_line(self):
        sh = sheet('Aad guray nameh\nJugad guray nameh', 'C Fmaj7 C\nC G C')
        self.assertEqual(sh['placement'], 'by stanza and line')
        self.assertEqual([g['chord'] for g in sh['stanzas'][0][0]['segments']], ['C', 'Fmaj7', 'C'])

    def test_semicolon_halves_keep_their_space(self):
        sh = sheet('Strong wind, Deep water; Tall trees, Warm fire', 'Am Em; Am Em')
        self.assertEqual(text(sh), 'Strong wind, Deep water; Tall trees, Warm fire')

    def test_repeat_is_a_direction_not_sung(self):
        line = sheet('Heya ho   (repeat)', 'Am Em')['stanzas'][0][0]
        self.assertEqual(line['direction'], 'repeat')
        self.assertNotIn('repeat', ''.join(g['text'] for g in line['segments']))

    def test_mismatch_gives_progression_not_guesses(self):
        sh = sheet('One\nTwo\nThree', 'Am\nC')
        self.assertIsNone(sh['placement']); self.assertEqual(sh['progression'], ['Am', 'C'])

    def test_run_on_line_is_not_placed(self):
        sh = sheet('a b c d e f g h i j k l', 'Am Dm Am Dm Am Dm C E Am Dm')
        self.assertIsNone(sh['placement'])

    def test_title_line_and_capo(self):
        sh = sheet('ÁBRETE CORAZÓN\n\nAbrete corazon', '(Capo III) Em C', title='Abrete Corazon')
        self.assertEqual(sh['capo'], 'III'); self.assertEqual(text(sh).strip(), 'Abrete corazon')

    def test_translation_goes_to_notes(self):
        sh = sheet('He kehau\n(Kehau=dew)', 'A D')
        self.assertEqual(sh['notes'], ['(Kehau=dew)'])

    def test_no_chords_no_sheet(self):
        self.assertIsNone(sheet('words', None))


if __name__ == '__main__': unittest.main()
