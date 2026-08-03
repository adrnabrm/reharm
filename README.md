# reharm

Live MIDI chord detector. Play a chord, get a name.

```bash
pip install -r requirements.txt
python main.py
```

Needs a MIDI keyboard. Opens a window with the chord name in big text.

```bash
python -m unittest test_reharm -v
```

Eventually this will have a recommendation system for chord substitution, to help me learn about reharmonization.

## How chord detection works

Ground truth is `reharm.py`: `_detect_chord` picks a root, `_classify` builds the quality string.

Rough pipeline:

1. Take every sounding MIDI note (`self.active`). Need at least 3.
2. Collapse to pitch classes (`note % 12`). Octave / doubling does not matter.
3. Bass = lowest sounding note’s pitch class.
4. For **each** pitch class as a candidate root, measure intervals above that root and run `_classify`.
5. Score candidates and keep the best name.

`_classify` does not match a fixed chord shape list. It reads roles independently:

| interval (semitones above root) | role |
| --- | --- |
| 3 / 4 | minor / major 3rd (`#9` if both) |
| 2 / 5 (no 3rd) | sus2 / sus4 |
| 6 / 7 / 8 | b5 / 5 / #5 — or `#11` / `b13` when the perfect 5 is also present |
| 10 / 11 | dominant 7 / maj7 |
| 9 | 6 (no 7th) or 13 (with a 7th) |
| 1 / 2 / 5 | b9 / 9 / 11 |

Then it sticks those bits into a name (`7`, `maj9`, `m11`, `13#11`, …) and counts how many *altered* tensions it used (`alt_count`).

Root scoring in `_detect_chord` (higher wins):

1. lower `cost = alt_count + (0 if root == bass else 1)`
2. prefer a plain triad quality
3. prefer a diatonic root for the selected key
4. prefer the bass as root

### Case 1 — C major triad

Notes: C E G → pitch classes `{0, 4, 7}`, bass `C`.

From root C, intervals `{0, 4, 7}`:

- major 3rd, perfect 5th, no 7th → quality `""`
- name: **C**

Other roots can also invent names (e.g. Em-ish / Am-ish readings), but they cost extra because they are not the bass and/or need alterations. Bass-as-root C wins.

### Case 2 — Cmaj7

Notes: C E G B → `{0, 4, 7, 11}`, bass `C`.

From root C:

- major 3rd, perfect 5th, maj7 (11) → quality `maj7`
- name: **Cmaj7**

Same idea if you omit the 5th (`C E B` → still `maj7`). The 5th is optional; the 3rd and 7th carry the label.

### Case 3 — C9#11

Notes: C E G Bb D F# → `{0, 4, 7, 10, 2, 6}`, bass `C`.

From root C:

- 3rd = major, 5th = perfect
- 7th = dominant (10) → base starts as a dominant
- 9 (2) present → degree bumps to `9`
- 6 present *with* the perfect 5 → `#11` (not b5)
- name: **C9#11**

If you drop the G, interval 6 has no perfect 5 beside it, so the same F# reads as **b5** → `C9b5`. The perfect 5 is what distinguishes `#11` from `b5` in this code.

### Case 4 — slash chord / root fight

Notes: E G C → `{0, 4, 7}`, lowest note E.

Same pitch classes as a C triad, but bass is E.

- root C → quality `""`, name `C/E`, cost `0 + 1` (not bass)
- root E → some Em-based reading, also scored

Here the C triad reading still wins on the remaining tie-breaks (plain triad, diatonic in C major), so you get **C/E**.

Richer inversions can lose that fight. Example: Cmaj7 in first inversion (E G B C) currently prefers an Em-based name, because from E the notes look cheap enough that “bass is root” outweighs the Cmaj7 slash reading. Root position and higher inversions of Cmaj7 still name as **Cmaj7**.

### Case 5 — ii–V–I as three separate detections

Play each chord root-position; detector names each hand shape on its own:

| notes | name |
| --- | --- |
| D F A C | **Dm7** |
| G B D F | **G7** |
| C E G B | **Cmaj7** |

No voice-leading memory — each settled `active` note set is classified from scratch with the rules above.
