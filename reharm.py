import select
import sys
import termios
import time
import tty

import mido

NAMES = ["C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
DEBOUNCE = 0.03
STABLE = 0.1

# (intervals..., quality) — largest matching subset wins
# rows without 7 are omit-5 shells (common jazz voicings)
_RAW = [
    (0, 1, 3, 4, 6, 8, 10, "7alt"),
    (0, 1, 4, 6, 8, 10, "7alt"),
    (0, 1, 3, 4, 6, 10, "7alt"),
    (0, 2, 4, 7, 9, 10, "13"),
    (0, 2, 4, 9, 10, "13"),
    (0, 1, 4, 7, 9, 10, "13b9"),
    (0, 1, 4, 9, 10, "13b9"),
    (0, 3, 4, 7, 9, 10, "13#9"),
    (0, 3, 4, 9, 10, "13#9"),
    (0, 2, 4, 6, 9, 10, "13b5"),
    (0, 2, 4, 8, 9, 10, "13#5"),
    (0, 2, 4, 6, 7, 9, 10, "13#11"),
    (0, 2, 4, 7, 9, 11, "maj13"),
    (0, 2, 4, 9, 11, "maj13"),
    (0, 2, 4, 6, 7, 9, 11, "maj13#11"),
    (0, 2, 4, 6, 9, 11, "maj13#11"),
    (0, 2, 3, 7, 9, 10, "m13"),
    (0, 2, 3, 9, 10, "m13"),
    (0, 2, 4, 5, 7, 10, "11"),
    (0, 2, 4, 5, 10, "11"),
    (0, 2, 3, 5, 7, 10, "m11"),
    (0, 2, 3, 5, 10, "m11"),
    (0, 2, 4, 5, 7, 11, "maj11"),
    (0, 2, 4, 5, 11, "maj11"),
    (0, 2, 4, 6, 7, 10, "9#11"),
    (0, 2, 4, 6, 7, 11, "maj7#11"),
    (0, 2, 4, 6, 11, "maj7#11"),
    (0, 2, 4, 7, 10, "9"),
    (0, 2, 4, 10, "9"),
    (0, 2, 3, 7, 10, "m9"),
    (0, 2, 3, 10, "m9"),
    (0, 2, 4, 7, 11, "maj9"),
    (0, 2, 4, 11, "maj9"),
    (0, 2, 3, 7, 11, "m9(maj7)"),
    (0, 2, 3, 11, "m9(maj7)"),
    (0, 1, 4, 7, 10, "7b9"),
    (0, 1, 4, 10, "7b9"),
    (0, 3, 4, 7, 10, "7#9"),
    (0, 3, 4, 10, "7#9"),
    (0, 1, 3, 4, 7, 10, "7b9#9"),
    (0, 1, 3, 4, 10, "7b9#9"),
    (0, 1, 4, 6, 10, "7b5b9"),
    (0, 1, 4, 8, 10, "7#5b9"),
    (0, 3, 4, 6, 10, "7b5#9"),
    (0, 3, 4, 8, 10, "7#5#9"),
    (0, 2, 4, 6, 10, "9b5"),
    (0, 2, 4, 8, 10, "9#5"),
    (0, 2, 4, 8, 11, "maj9#5"),
    (0, 1, 5, 7, 10, "7b9sus4"),
    (0, 1, 5, 10, "7b9sus4"),
    (0, 2, 5, 7, 10, "9sus4"),
    (0, 2, 5, 10, "9sus4"),
    (0, 2, 5, 7, 9, 10, "13sus4"),
    (0, 2, 5, 9, 10, "13sus4"),
    (0, 4, 6, 7, 10, "7#11"),
    (0, 4, 6, 10, "7b5"),
    (0, 4, 8, 10, "7#5"),
    (0, 4, 8, 11, "maj7#5"),
    (0, 4, 6, 11, "maj7b5"),
    (0, 5, 7, 10, "7sus4"),
    (0, 5, 7, 11, "maj7sus4"),
    (0, 2, 4, 7, 9, "6/9"),
    (0, 2, 4, 9, "6/9"),
    (0, 2, 3, 7, 9, "m6/9"),
    (0, 2, 3, 9, "m6/9"),
    (0, 4, 7, 9, "6"),
    (0, 4, 9, "6"),
    (0, 3, 7, 9, "m6"),
    (0, 3, 9, "m6"),
    (0, 4, 7, 10, "7"),
    (0, 4, 7, 11, "maj7"),
    (0, 3, 7, 10, "m7"),
    (0, 3, 7, 11, "m(maj7)"),
    (0, 3, 6, 10, "m7b5"),
    (0, 3, 6, 9, "dim7"),
    (0, 3, 6, 11, "dim(maj7)"),
    (0, 2, 4, 7, "add9"),
    (0, 2, 4, "add9"),
    (0, 2, 3, 7, "madd9"),
    (0, 2, 3, "madd9"),
    (0, 4, 5, 7, "add11"),
    (0, 4, 5, "add11"),
    (0, 4, 10, "7"),
    (0, 4, 11, "maj7"),
    (0, 3, 10, "m7"),
    (0, 3, 11, "m(maj7)"),
    (0, 3, 6, "dim"),
    (0, 4, 8, "aug"),
    (0, 5, 7, "sus4"),
    (0, 2, 7, "sus2"),
    (0, 5, 10, "7sus4"),
    (0, 4, 7, ""),
    (0, 3, 7, "m"),
]

TEMPLATES = [(frozenset(row[:-1]), row[-1]) for row in _RAW]


class Reharm:
    """Live MIDI chord detector.

    Tracks which notes are sounding, waits a moment for the hand to settle,
    then names the chord by matching pitch-class shapes against TEMPLATES.
    """

    def __init__(self, port_name=None, ui=False):
        """Set up note state. port_name picks a MIDI input; None = default.

        ui=True opens a window with the chord in big text.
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

    def _match_root(self, pcs, root, bass):
        """Richest template for one root. Returns (name, size) or (None, 0)."""
        intervals = frozenset((p - root) % 12 for p in pcs)
        best, best_size = None, 0
        for template, quality in TEMPLATES:
            if template <= intervals and len(template) > best_size:
                name = NAMES[root] + quality
                if bass != root:
                    name += "/" + NAMES[bass]
                best, best_size = name, len(template)
        return best, best_size

    def _detect_chord(self):
        """Name the current chord, e.g. 'Cmaj7' or 'Dm7/F'.

        1. Collapse sounding MIDI notes to 12 pitch classes (ignore octave).
        2. Lowest note is the bass — try that as root first.
        3. Only if bass-as-root fails, try other pitch classes (slash chords).
        4. For a root, match the richest TEMPLATES entry inside its intervals.
        """
        if len(self.active) < 3:
            return None

        pcs = {n % 12 for n in self.active}
        bass = min(self.active) % 12

        name, _ = self._match_root(pcs, bass, bass)
        if name:
            return name

        best, best_size = None, 0
        for root in pcs:
            if root == bass:
                continue
            name, size = self._match_root(pcs, root, bass)
            if name and size > best_size:
                best, best_size = name, size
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
            time.sleep(0.005)
            self._clear_if_requested()
            for msg in port.iter_pending():
                if msg.type in ("note_on", "note_off", "control_change"):
                    self._apply(msg)
                    settled = time.monotonic()

    def _emit(self, port):
        """Print only after the same name holds for STABLE seconds."""
        name = self._detect_chord()
        if not name:
            self.last_name = None
            return

        end = time.monotonic() + STABLE
        while time.monotonic() < end:
            time.sleep(0.005)
            self._clear_if_requested()
            dirty = False
            for msg in port.iter_pending():
                if msg.type in ("note_on", "note_off", "control_change"):
                    self._apply(msg)
                    dirty = True
            if dirty:
                self._settle(port)
                if self._detect_chord() != name:
                    return

        if self._detect_chord() == name and name != self.last_name:
            self._show(name)
            self.last_name = name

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
