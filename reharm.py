import select
import sys
import termios
import time
import tty

import mido

SHARP_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
FLAT_NAMES = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
# key menu: flats, except F# instead of Gb
KEY_CHOICES = ["C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
MODES = ("major", "minor")
_SCALES = {
    "major": (0, 2, 4, 5, 7, 9, 11),
    "minor": (0, 2, 3, 5, 7, 8, 10),
}
# major tonics whose key signature uses sharps (G D A E B F# C#)
_SHARP_MAJOR = {1, 2, 4, 6, 7, 9, 11}
_NAME_TO_PC = {}
for _names in (SHARP_NAMES, FLAT_NAMES):
    for _i, _n in enumerate(_names):
        _NAME_TO_PC[_n] = _i
DEBOUNCE = 0.05
STABLE = 0.04


def _spellings(key, mode):
    """Pitch-class names for chord labels (sharps vs flats)."""
    if "#" in key:
        return SHARP_NAMES
    if "b" in key:
        return FLAT_NAMES
    tonic = _NAME_TO_PC[key]
    major_tonic = tonic if mode == "major" else (tonic + 3) % 12
    # C major / A minor: prefer sharps (C# not Db)
    if major_tonic == 0 or major_tonic in _SHARP_MAJOR:
        return SHARP_NAMES
    return FLAT_NAMES

_TRIADS = frozenset({"", "m", "dim", "aug", "sus2", "sus4"})


def _classify(intervals):
    """Read one root's intervals (semitones above that root) as a quality.

    Rather than matching the whole shape against a fixed list, the 3rd,
    5th, 7th and any tensions are each read independently, so extensions
    stack in any combination/order without needing their own template.
    Returns (quality_suffix, alt_count) or None if there's no 3rd/sus to
    hang a chord on. alt_count (fewer = more natural) breaks ties when a
    note set fits more than one root.
    """
    has = lambda i: i in intervals

    m3, M3 = has(3), has(4)
    sharp9 = m3 and M3
    if M3:
        third = "M"
    elif m3:
        third = "m"
    elif has(5):
        third = "sus4"
    elif has(2):
        third = "sus2"
    else:
        return None

    perfect5 = has(7)
    flat5 = has(6) and not perfect5
    sharp5 = has(8) and not perfect5
    sharp11 = has(6) and perfect5
    flat13 = has(8) and perfect5
    flat9 = has(1)
    natural9 = has(2) and third != "sus2"
    natural11 = has(5) and third != "sus4"

    dim_shape = third == "m" and flat5
    if has(10):
        seventh = "7"
    elif has(11):
        seventh = "maj7"
    elif dim_shape and has(9):
        seventh = "dim7"
    else:
        seventh = None
    six = seventh is None and has(9)
    natural13 = seventh is not None and seventh != "dim7" and has(9)
    degree = 13 if natural13 else 11 if natural11 else 9 if natural9 else 7

    # dim-family/aug names already bake one altered 5th into the word; track
    # which one so a rare "both b5 and #5 present" voicing doesn't lose the
    # other (e.g. a genuinely altered dominant with no perfect 5th at all).
    baked_flat5 = baked_sharp5 = False

    if third in ("sus2", "sus4"):
        if seventh == "7":
            word = str(degree)
        elif seventh == "maj7":
            word = "maj7" if degree == 7 else "maj" + str(degree)
        elif six or natural9 or natural11:
            return None  # no clean name for a bare sus triad plus a stray tension
        else:
            word = ""
        base = word + third
    elif seventh == "dim7":
        if degree != 7:
            return None  # extended fully-diminished chords aren't a standard shape
        base, baked_flat5 = "dim7", True
    elif seventh == "7" and dim_shape:
        base, baked_flat5 = "m" + ("7" if degree == 7 else str(degree)) + "b5", True
    elif seventh == "maj7" and dim_shape:
        if degree != 7:
            return None
        base, baked_flat5 = "dim(maj7)", True
    elif seventh == "maj7" and third == "m":
        base = "m" + (str(degree) if degree != 7 else "") + "(maj7)"
    elif seventh == "7":
        base = ("m" if third == "m" else "") + str(degree)
    elif seventh == "maj7":
        base = "maj7" if degree == 7 else "maj" + str(degree)
    elif six:
        if natural11:
            return None  # no standard name for a 6th chord with an 11th, no 7th
        base = ("m" if third == "m" else "") + ("6/9" if natural9 else "6")
    elif natural9 or natural11:
        prefix = "m" if third == "m" else ""
        base = prefix + "add9/11" if natural9 and natural11 else prefix + "add" + str(degree)
    elif third == "m":
        base, baked_flat5 = ("dim", True) if flat5 else ("m", False)
    else:
        base, baked_sharp5 = ("aug", True) if sharp5 else ("", False)

    alts = "b5" if flat5 and not baked_flat5 else ""
    alts += "#5" if sharp5 and not baked_sharp5 else ""
    alts += "#11" if sharp11 else ""
    alts += "b13" if flat13 else ""
    alts += "b9" if flat9 else ""
    alts += "#9" if sharp9 else ""
    alt_count = (
        (flat5 and not baked_flat5) + (sharp5 and not baked_sharp5)
        + sharp11 + flat13 + flat9 + sharp9
    )

    return base + alts, alt_count


class Reharm:
    """Live MIDI chord detector.

    Tracks which notes are sounding, waits a moment for the hand to settle,
    then names the chord by classifying each pitch class's role (3rd, 5th,
    7th, tension) relative to a candidate root.
    """

    def __init__(self, port_name=None, ui=False, key="C", mode="major"):
        """Set up note state. port_name picks a MIDI input; None = default.

        ui=True opens a window with the chord in big text.
        key/mode break naming ties toward diatonic roots.
        """
        self.port_name = port_name
        self.ui = ui
        self.held = set()  # keys physically down
        self.active = set()  # notes still sounding (includes pedal sustain)
        self.pedal = False
        self.last_name = None
        self._root = None
        self._label = None
        self._running = True
        self.set_key(key, mode)

    def set_key(self, key, mode="major"):
        """Set tonal center used for root tie-breaks and note spelling."""
        if key not in _NAME_TO_PC:
            raise ValueError(f"unknown key {key!r}")
        if mode not in _SCALES:
            raise ValueError(f"unknown mode {mode!r}")
        tonic = _NAME_TO_PC[key]
        self.mode = mode
        # keep menu spelling (Eb stays Eb; don't rewrite to D#)
        self.key = KEY_CHOICES[tonic]
        self.names = list(_spellings(self.key, mode))
        self.diatonic = {(tonic + i) % 12 for i in _SCALES[mode]}

    def _match_root(self, pcs, root, bass):
        """Classify the notes from one root. Returns (name, alt_count, quality) or (None, 0, None)."""
        intervals = frozenset((p - root) % 12 for p in pcs)
        result = _classify(intervals)
        if result is None:
            return None, 0, None
        quality, alt_count = result
        name = self.names[root] + quality
        if bass != root:
            name += "/" + self.names[bass]
        return name, alt_count, quality

    def _detect_chord(self):
        """Name the current chord, e.g. 'Cmaj7' or 'Dm7/F'.

        1. Collapse sounding MIDI notes to 12 pitch classes (ignore octave).
        2. Try every pitch class as root; classify its 3rd/5th/7th/tensions.
        3. Prefer the root needing the fewest altered tensions (b9/#9/#11),
           treating "not the bass note" as one more alteration — a chord is
           almost always read from the note you're holding on the bottom.
        4. Still tied → prefer a triad, then a diatonic root, then the bass.
        """
        if len(self.active) < 3:
            return None

        pcs = {n % 12 for n in self.active}
        bass = min(self.active) % 12

        best, best_key = None, None
        for root in pcs:
            name, alt_count, quality = self._match_root(pcs, root, bass)
            if not name:
                continue
            cost = alt_count + (0 if root == bass else 1)
            key = (-cost, quality in _TRIADS, root in self.diatonic, root == bass)
            if best_key is None or key > best_key:
                best, best_key = name, key
        return best

    def _apply(self, msg):
        """Update held/active notes from one MIDI message.

        Sustain pedal (CC64): while down, note-offs stay in active so you can
        stack a chord; on release, active snaps back to keys still held.
        """
        if msg.type == "control_change" and msg.control == 64:
            self.pedal = msg.value >= 64
            if not self.pedal:
                self.active = set(self.held)
            return

        if msg.type == "note_on" and msg.velocity > 0:
            self.held.add(msg.note)
            self.active.add(msg.note)
        elif msg.type in ("note_off", "note_on"):
            self.held.discard(msg.note)
            if not self.pedal:
                self.active.discard(msg.note)

    def _clear_if_requested(self):
        """Press 'c' in the terminal to clear the screen."""
        if not select.select([sys.stdin], [], [], 0)[0]:
            return
        if sys.stdin.read(1).lower() == "c":
            print("\033[2J\033[H", end="", flush=True)

    def _settle(self, port):
        """Wait until notes stop changing so mid-roll junk isn't named."""
        settled = time.monotonic()
        while time.monotonic() - settled < DEBOUNCE:
            time.sleep(0.001)
            self._clear_if_requested()
            for msg in port.iter_pending():
                if msg.type in ("note_on", "note_off", "control_change"):
                    self._apply(msg)
                    settled = time.monotonic()

    def _emit(self, port):
        """Print only after the same name holds for STABLE seconds.

        If the chord changes mid-wait, retry on the new one instead of
        waiting for another MIDI event (that was dropping fast switches).
        """
        while True:
            name = self._detect_chord()
            if not name:
                self.last_name = None
                return

            end = time.monotonic() + STABLE
            changed = False
            while time.monotonic() < end:
                time.sleep(0.001)
                self._clear_if_requested()
                dirty = False
                for msg in port.iter_pending():
                    if msg.type in ("note_on", "note_off", "control_change"):
                        self._apply(msg)
                        dirty = True
                if dirty:
                    self._settle(port)
                    if self._detect_chord() != name:
                        changed = True
                        break
            if changed:
                continue

            if self._detect_chord() == name and name != self.last_name:
                self._show(name)
                self.last_name = name
            return

    def _show(self, name):
        """Print chord, or update the big-text window if ui=True."""
        if self._label is not None:
            self._root.after(0, lambda n=name: self._label.config(text=n))
        else:
            print(name)

    def _listen(self, port):
        """MIDI poll loop shared by CLI and UI."""
        while self._running:
            if not self.ui:
                self._clear_if_requested()
            msg = port.receive(block=False)
            if msg is None:
                time.sleep(0.001)
                continue
            if msg.type not in ("note_on", "note_off", "control_change"):
                continue
            self._apply(msg)
            self._settle(port)
            self._emit(port)

    def _run_ui(self):
        """One window, one big label; MIDI runs on a side thread."""
        import threading
        import tkinter as tk

        self._root = tk.Tk()
        self._root.title("reharm")
        self._root.geometry("900x400")

        bar = tk.Frame(self._root)
        bar.pack(fill="x", padx=8, pady=8)
        tk.Label(bar, text="Key").pack(side="left")
        key_var = tk.StringVar(value=self.key)
        mode_var = tk.StringVar(value=self.mode)

        def on_key_change(*_):
            self.set_key(key_var.get(), mode_var.get())
            key_var.set(self.key)
            self.last_name = None

        tk.OptionMenu(bar, key_var, *KEY_CHOICES, command=lambda *_: on_key_change()).pack(
            side="left", padx=(4, 12)
        )
        tk.OptionMenu(bar, mode_var, *MODES, command=lambda *_: on_key_change()).pack(
            side="left"
        )

        self._label = tk.Label(self._root, text="", font=("Helvetica", 120))
        self._label.pack(expand=True, fill="both")

        def on_close():
            self._running = False
            self._root.destroy()

        self._root.protocol("WM_DELETE_WINDOW", on_close)

        def midi_thread():
            with mido.open_input(self.port_name) as port:
                self._listen(port)

        threading.Thread(target=midi_thread, daemon=True).start()
        self._root.mainloop()

    def run(self):
        """Open the MIDI port and print chords as you play. Press 'c' to clear."""
        if self.ui:
            self._run_ui()
            return

        fd = sys.stdin.fileno()
        old_term = termios.tcgetattr(fd)
        tty.setcbreak(fd)
        try:
            with mido.open_input(self.port_name) as port:
                print("Listening for MIDI messages... (c = clear)")
                try:
                    self._listen(port)
                finally:
                    print("Exiting...")
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_term)
