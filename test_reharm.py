"""Chord naming tests for reharm._classify and Reharm._detect_chord."""

import itertools
import unittest

from reharm import FLAT_NAMES, SHARP_NAMES, Reharm, _classify


def quality(intervals):
    result = _classify(frozenset(intervals))
    return None if result is None else result[0]


def detect(notes, key="C", mode="major"):
    rh = Reharm.__new__(Reharm)
    rh.set_key(key, mode)
    rh.active = set(notes)
    return rh._detect_chord()


def pcs_to_midi(pcs, bass_pc=None, octave=4):
    """Pitch classes -> MIDI notes. Lowest note is bass_pc (default: first)."""
    pcs = list(pcs)
    if bass_pc is None:
        bass_pc = pcs[0]
    notes = [12 * octave + bass_pc]
    for pc in pcs:
        if pc == bass_pc:
            continue
        n = 12 * octave + pc
        if n <= notes[0]:
            n += 12
        notes.append(n)
    return notes


class TestClassifyTriads(unittest.TestCase):
    CASES = [
        ((0, 4, 7), ""),
        ((0, 3, 7), "m"),
        ((0, 3, 6), "dim"),
        ((0, 4, 8), "aug"),
        ((0, 5, 7), "sus4"),
        ((0, 2, 7), "sus2"),
        ((0, 4, 6), "b5"),
    ]

    def test_triads(self):
        for ivs, expected in self.CASES:
            with self.subTest(ivs=ivs, expected=expected):
                self.assertEqual(quality(ivs), expected)


class TestClassifySevenths(unittest.TestCase):
    CASES = [
        ((0, 4, 7, 10), "7"),
        ((0, 4, 7, 11), "maj7"),
        ((0, 3, 7, 10), "m7"),
        ((0, 3, 7, 11), "m(maj7)"),
        ((0, 3, 6, 10), "m7b5"),
        ((0, 3, 6, 9), "dim7"),
        ((0, 3, 6, 11), "dim(maj7)"),
        ((0, 5, 7, 10), "7sus4"),
        ((0, 5, 7, 11), "maj7sus4"),
        ((0, 4, 6, 10), "7b5"),
        ((0, 4, 8, 10), "7#5"),
        ((0, 4, 6, 11), "maj7b5"),
        ((0, 4, 8, 11), "maj7#5"),
    ]

    def test_sevenths(self):
        for ivs, expected in self.CASES:
            with self.subTest(ivs=ivs, expected=expected):
                self.assertEqual(quality(ivs), expected)


class TestClassifySixAndAdd(unittest.TestCase):
    CASES = [
        ((0, 4, 7, 9), "6"),
        ((0, 3, 7, 9), "m6"),
        ((0, 2, 4, 7, 9), "6/9"),
        ((0, 2, 3, 7, 9), "m6/9"),
        ((0, 2, 4, 7), "add9"),
        ((0, 2, 3, 7), "madd9"),
        ((0, 4, 5, 7), "add11"),
        ((0, 2, 4, 5, 7), "add9/11"),
    ]

    def test_six_and_add(self):
        for ivs, expected in self.CASES:
            with self.subTest(ivs=ivs, expected=expected):
                self.assertEqual(quality(ivs), expected)


class TestClassifyOmitFive(unittest.TestCase):
    """Common jazz shells / omit-5 shapes still name the chord."""

    CASES = [
        ((0, 4, 10), "7"),
        ((0, 4, 11), "maj7"),
        ((0, 3, 10), "m7"),
        ((0, 3, 11), "m(maj7)"),
        ((0, 5, 10), "7sus4"),
        ((0, 4, 9), "6"),
        ((0, 3, 9), "m6"),
        ((0, 2, 4), "add9"),
        ((0, 2, 3), "madd9"),
        ((0, 4, 5), "add11"),
        ((0, 2, 4, 10), "9"),
        ((0, 2, 3, 10), "m9"),
        ((0, 2, 4, 11), "maj9"),
        ((0, 2, 3, 11), "m9(maj7)"),
        ((0, 2, 4, 5, 10), "11"),
        ((0, 2, 3, 5, 10), "m11"),
        ((0, 2, 4, 5, 11), "maj11"),
        ((0, 2, 4, 9, 10), "13"),
        ((0, 2, 3, 9, 10), "m13"),
        ((0, 2, 4, 9, 11), "maj13"),
        ((0, 1, 4, 10), "7b9"),
        ((0, 3, 4, 10), "7#9"),
        ((0, 2, 5, 10), "9sus4"),
        ((0, 2, 5, 9, 10), "13sus4"),
    ]

    def test_omit_five(self):
        for ivs, expected in self.CASES:
            with self.subTest(ivs=ivs, expected=expected):
                self.assertEqual(quality(ivs), expected)


class TestClassifyNinthsEleventhsThirteenths(unittest.TestCase):
    CASES = [
        ((0, 2, 4, 7, 10), "9"),
        ((0, 2, 3, 7, 10), "m9"),
        ((0, 2, 4, 7, 11), "maj9"),
        ((0, 2, 3, 7, 11), "m9(maj7)"),
        ((0, 2, 4, 5, 7, 10), "11"),
        ((0, 2, 3, 5, 7, 10), "m11"),
        ((0, 2, 4, 5, 7, 11), "maj11"),
        ((0, 2, 4, 7, 9, 10), "13"),
        ((0, 2, 3, 7, 9, 10), "m13"),
        ((0, 2, 4, 7, 9, 11), "maj13"),
        ((0, 2, 5, 7, 10), "9sus4"),
        ((0, 2, 5, 7, 9, 10), "13sus4"),
    ]

    def test_extensions(self):
        for ivs, expected in self.CASES:
            with self.subTest(ivs=ivs, expected=expected):
                self.assertEqual(quality(ivs), expected)


class TestClassifyAlterations(unittest.TestCase):
    CASES = [
        ((0, 1, 4, 7, 10), "7b9"),
        ((0, 3, 4, 7, 10), "7#9"),
        ((0, 1, 3, 4, 7, 10), "7b9#9"),
        ((0, 4, 6, 7, 10), "7#11"),
        ((0, 4, 7, 8, 10), "7b13"),
        ((0, 2, 4, 6, 7, 10), "9#11"),
        ((0, 2, 4, 6, 7, 11), "maj9#11"),
        ((0, 2, 4, 6, 10), "9b5"),
        ((0, 2, 4, 8, 10), "9#5"),
        ((0, 2, 4, 8, 11), "maj9#5"),
        ((0, 1, 4, 7, 9, 10), "13b9"),
        ((0, 3, 4, 7, 9, 10), "13#9"),
        ((0, 2, 4, 6, 9, 10), "13b5"),
        ((0, 2, 4, 8, 9, 10), "13#5"),
        ((0, 2, 4, 6, 7, 9, 10), "13#11"),
        ((0, 2, 4, 6, 7, 9, 11), "maj13#11"),
        ((0, 1, 4, 6, 10), "7b5b9"),
        ((0, 1, 4, 8, 10), "7#5b9"),
        ((0, 3, 4, 6, 10), "7b5#9"),
        ((0, 3, 4, 8, 10), "7#5#9"),
        ((0, 1, 5, 7, 10), "7sus4b9"),
        ((0, 1, 3, 4, 6, 8, 10), "7b5#5b9#9"),
    ]

    def test_alterations(self):
        for ivs, expected in self.CASES:
            with self.subTest(ivs=ivs, expected=expected):
                self.assertEqual(quality(ivs), expected)


class TestClassifyExtensionPairings(unittest.TestCase):
    """Stack tensions in different combinations; order of notes must not matter."""

    PAIRINGS = [
        ((0, 2, 4, 6, 7, 9, 10), "13#11"),
        ((0, 1, 2, 4, 7, 9, 10), "13b9"),  # 9 + b9 both present → still 13b9
        ((0, 2, 3, 4, 7, 9, 10), "13#9"),
        ((0, 1, 2, 4, 6, 7, 10), "9#11b9"),
        ((0, 2, 4, 5, 7, 9, 10), "13"),  # 11 + 13 → degree 13
        ((0, 2, 3, 5, 7, 9, 10), "m13"),
        ((0, 2, 4, 5, 6, 7, 11), "maj11#11"),
        ((0, 2, 4, 7, 8, 10), "9b13"),
        ((0, 1, 4, 6, 7, 10), "7#11b9"),
        ((0, 3, 4, 6, 7, 10), "7#11#9"),
        ((0, 1, 3, 4, 7, 9, 10), "13b9#9"),
        ((0, 2, 3, 5, 7, 11), "m11(maj7)"),
        ((0, 2, 3, 7, 9, 11), "m13(maj7)"),
    ]

    def test_pairings(self):
        for ivs, expected in self.PAIRINGS:
            with self.subTest(ivs=ivs, expected=expected):
                self.assertEqual(quality(ivs), expected)

    def test_interval_order_irrelevant(self):
        ivs = (0, 2, 4, 6, 7, 9, 10)
        expected = quality(ivs)
        for perm in itertools.islice(itertools.permutations(ivs), 24):
            with self.subTest(perm=perm):
                self.assertEqual(quality(perm), expected)


class TestClassifyRejects(unittest.TestCase):
    def test_no_third_or_sus(self):
        self.assertIsNone(quality((0, 7)))
        self.assertIsNone(quality((0, 7, 10)))
        self.assertIsNone(quality((0,)))

    def test_bare_sus_plus_stray_tension(self):
        self.assertIsNone(quality((0, 5, 7, 9)))
        self.assertIsNone(quality((0, 2, 7, 9)))


class TestDetectBasicVoicings(unittest.TestCase):
    CASES = [
        ([60, 64, 67], "C"),
        ([60, 63, 67], "Cm"),
        ([60, 63, 66], "Cdim"),
        ([60, 64, 68], "Caug"),
        ([60, 65, 67], "Csus4"),
        ([60, 62, 67], "Csus2"),
        ([60, 64, 67, 70], "C7"),
        ([60, 64, 67, 71], "Cmaj7"),
        ([60, 63, 67, 70], "Cm7"),
        ([60, 63, 67, 71], "Cm(maj7)"),
        ([60, 63, 66, 70], "Cm7b5"),
        ([60, 63, 66, 69], "Cdim7"),
        ([62, 65, 69, 72], "Dm7"),
        ([67, 71, 74, 77], "G7"),
        ([65, 69, 72, 76], "Fmaj7"),
        ([57, 60, 64, 67], "Am7"),
        ([66, 69, 72, 76], "F#m7b5"),
        ([60, 64, 67, 69], "C6"),
        ([60, 62, 64, 67], "Cadd9"),
        ([60, 62, 64, 67, 69], "C6/9"),
    ]

    def test_close_voicings(self):
        for notes, expected in self.CASES:
            with self.subTest(notes=notes, expected=expected):
                self.assertEqual(detect(notes), expected)


class TestDetectShapesAndSpreads(unittest.TestCase):
    """Same chord, different piano shapes / octaves."""

    def test_cmaj7_shapes(self):
        shapes = [
            [60, 64, 67, 71],  # close
            [48, 64, 67, 71],  # open / root-low
            [60, 67, 71, 76],  # drop-2-ish
            [48, 64, 71],  # shell R-3-7
            [48, 55, 64, 71],  # R-5-3-7 spread
            [36, 60, 64, 71],  # low root + cluster
        ]
        for notes in shapes:
            with self.subTest(notes=notes):
                self.assertEqual(detect(notes), "Cmaj7")

    def test_dm7_shapes(self):
        shapes = [
            [62, 65, 69, 72],
            [50, 65, 69, 72],
            [50, 57, 65, 72],
            [50, 65, 72],  # shell
        ]
        for notes in shapes:
            with self.subTest(notes=notes):
                self.assertEqual(detect(notes), "Dm7")

    def test_g7_shapes(self):
        shapes = [
            [55, 59, 62, 65],
            [43, 59, 62, 65],
            [55, 59, 65],  # shell
            [55, 62, 65, 71],
        ]
        for notes in shapes:
            with self.subTest(notes=notes):
                self.assertEqual(detect(notes), "G7")

    def test_c9_sharp11_shapes(self):
        # #11 needs the perfect 5 present; without it the tritone reads as b5
        shapes = [
            [48, 64, 67, 70, 74, 78],
            [48, 60, 64, 67, 70, 74, 78],
            [36, 64, 67, 70, 74, 78],
        ]
        for notes in shapes:
            with self.subTest(notes=notes):
                self.assertEqual(detect(notes), "C9#11")

    def test_omit_five_sharp11_reads_as_flat5(self):
        self.assertEqual(detect([60, 64, 70, 74, 78]), "C9b5")
        self.assertEqual(quality((0, 2, 4, 6, 10)), "9b5")

    def test_pitch_class_collapse(self):
        # doubled notes / octaves must not change the name
        self.assertEqual(detect([48, 60, 64, 67, 72, 76]), "C")
        self.assertEqual(detect([60, 64, 67, 72, 76, 79, 84]), "C")


class TestDetectExtendedVoicings(unittest.TestCase):
    CASES = [
        ([60, 64, 67, 70, 74], "C9"),
        ([60, 63, 67, 70, 74], "Cm9"),
        ([60, 64, 67, 71, 74], "Cmaj9"),
        ([60, 63, 67, 71, 74], "Cm9(maj7)"),
        ([60, 64, 67, 70, 74, 77], "C11"),
        ([60, 63, 67, 70, 74, 77], "Cm11"),
        ([60, 64, 67, 70, 74, 81], "C13"),
        ([60, 63, 67, 70, 74, 81], "Cm13"),
        ([60, 64, 67, 71, 74, 81], "Cmaj13"),
        ([60, 64, 67, 70, 74, 78], "C9#11"),
        ([60, 64, 67, 70, 74, 78, 81], "C13#11"),
        ([60, 64, 67, 70, 73], "C7b9"),
        ([60, 63, 64, 67, 70], "C7#9"),
        ([60, 64, 67, 70, 73, 81], "C13b9"),
        ([55, 59, 62, 65, 69, 76], "G13"),
        ([55, 60, 62, 65, 69], "G9sus4"),
        ([59, 63, 66, 69, 72], "B7b9"),
    ]

    def test_extended(self):
        for notes, expected in self.CASES:
            with self.subTest(notes=notes, expected=expected):
                self.assertEqual(detect(notes), expected)


class TestDetectSlashAndInversions(unittest.TestCase):
    def test_inversions_of_c(self):
        self.assertEqual(detect([52, 55, 60]), "C/E")
        self.assertEqual(detect([55, 60, 64]), "C/G")

    def test_inversions_of_cmaj7(self):
        # 2nd / 3rd inversion keep the Cmaj7 reading; 1st inversion currently
        # prefers an Em-based name (bass-as-root cost isn't enough there).
        self.assertEqual(detect([55, 59, 60, 64]), "Cmaj7/G")
        self.assertEqual(detect([59, 60, 64, 67]), "Cmaj7/B")

    def test_dominant_inversions(self):
        self.assertEqual(detect([55, 58, 60, 64]), "C7/G")
        self.assertEqual(detect([58, 60, 64, 67]), "C7/A#")
        self.assertEqual(detect([50, 55, 59, 65]), "G7/D")
        self.assertEqual(detect([53, 55, 59, 62]), "G7/F")

    def test_slash_bass_wins_over_upper_structure(self):
        # root in bass beats an equally-valid upper-structure reading
        self.assertEqual(detect([48, 64, 67, 70, 74, 78]), "C9#11")
        self.assertEqual(detect([55, 59, 62, 65]), "G7")


class TestDetectProgressionPairings(unittest.TestCase):
    """Usual chord pairs / chains as you'd actually play them."""

    def test_ii_v_i_c_major(self):
        self.assertEqual(detect([50, 53, 57, 60]), "Dm7")
        self.assertEqual(detect([55, 59, 62, 65]), "G7")
        self.assertEqual(detect([48, 52, 55, 59]), "Cmaj7")

    def test_ii_v_i_minor(self):
        # Dm7b5 → G7b9 → Cm
        self.assertEqual(detect([50, 53, 56, 60]), "Dm7b5")
        self.assertEqual(detect([55, 59, 62, 65, 68]), "G7b9")
        self.assertEqual(detect([48, 51, 55]), "Cm")

    def test_I_vi_ii_V(self):
        self.assertEqual(detect([48, 52, 55, 59]), "Cmaj7")
        self.assertEqual(detect([45, 48, 52, 55]), "Am7")
        self.assertEqual(detect([50, 53, 57, 60]), "Dm7")
        self.assertEqual(detect([55, 59, 62, 65]), "G7")

    def test_tonic_dominant_pair(self):
        self.assertEqual(detect([60, 64, 67]), "C")
        self.assertEqual(detect([55, 59, 62, 65]), "G7")

    def test_backdoor_ii_V(self):
        # Fm7 → Bb7 → Cmaj7
        self.assertEqual(detect([53, 56, 60, 63]), "Fm7")
        self.assertEqual(detect([58, 62, 65, 68]), "A#7")  # sharp-key spelling in C
        self.assertEqual(detect([48, 52, 55, 59]), "Cmaj7")

    def test_backdoor_flat_key_spelling(self):
        self.assertEqual(detect([58, 62, 65, 68], key="Eb"), "Bb7")


class TestDetectTransposeInvariance(unittest.TestCase):
    def test_maj7_all_roots(self):
        for root in range(12):
            notes = [60 + root, 64 + root, 67 + root, 71 + root]
            with self.subTest(root=root):
                name = detect(notes)
                self.assertTrue(name.endswith("maj7"), name)
                self.assertEqual(name[: -len("maj7")], SHARP_NAMES[root % 12])

    def test_m7_all_roots(self):
        for root in range(12):
            notes = pcs_to_midi([(root + i) % 12 for i in (0, 3, 7, 10)], bass_pc=root)
            with self.subTest(root=root):
                self.assertEqual(detect(notes), f"{SHARP_NAMES[root]}m7")

    def test_dominant_13_all_roots(self):
        for root in range(12):
            ivs = (0, 2, 4, 7, 9, 10)
            notes = pcs_to_midi([(root + i) % 12 for i in ivs], bass_pc=root)
            with self.subTest(root=root):
                self.assertEqual(detect(notes), f"{SHARP_NAMES[root]}13")


class TestSpellingByKey(unittest.TestCase):
    def test_sharp_key(self):
        self.assertEqual(detect([66, 70, 73, 77], key="F#"), "F#maj7")
        self.assertEqual(detect([61, 65, 68, 72], key="A"), "C#maj7")

    def test_flat_key(self):
        self.assertEqual(detect([51, 55, 58, 62], key="Eb"), "Ebmaj7")
        self.assertEqual(detect([58, 62, 65, 68], key="Bb"), "Bb7")
        self.assertEqual(detect([56, 60, 63, 67], key="Ab"), "Abmaj7")

    def test_set_key_updates_names(self):
        rh = Reharm(key="C", mode="major")
        self.assertEqual(rh.names, list(SHARP_NAMES))
        rh.set_key("Eb", "major")
        self.assertEqual(rh.names, list(FLAT_NAMES))
        rh.set_key("F#", "major")
        self.assertEqual(rh.names, list(SHARP_NAMES))


class TestDetectGuards(unittest.TestCase):
    def test_fewer_than_three_notes(self):
        self.assertIsNone(detect([]))
        self.assertIsNone(detect([60]))
        self.assertIsNone(detect([60, 64]))

    def test_root_and_third_with_octave_doubling(self):
        # three MIDI notes, two pitch classes → major omit-5 triad
        self.assertEqual(detect([60, 64, 72]), "C")


class TestClassifyFuzz(unittest.TestCase):
    def test_no_crash_on_all_small_sets(self):
        for size in range(1, 8):
            for combo in itertools.combinations(range(12), size):
                try:
                    _classify(frozenset(combo))
                except Exception as exc:  # noqa: BLE001 - fuzz must never raise
                    self.fail(f"_classify({combo}) raised {exc!r}")


class TestPcsHelperRoundtrip(unittest.TestCase):
    def test_detect_from_pcs_helper(self):
        for root, q, ivs in [
            (0, "maj7", (0, 4, 7, 11)),
            (2, "m7", (0, 3, 7, 10)),
            (7, "7", (0, 4, 7, 10)),
            (5, "maj9", (0, 2, 4, 7, 11)),
            (9, "m11", (0, 2, 3, 5, 7, 10)),
        ]:
            notes = pcs_to_midi([(root + i) % 12 for i in ivs], bass_pc=root)
            with self.subTest(root=root, q=q):
                self.assertEqual(detect(notes), f"{SHARP_NAMES[root]}{q}")


if __name__ == "__main__":
    unittest.main()
