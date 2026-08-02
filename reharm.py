import mido
from music21 import chord, harmony, pitch


class Reharm:
    def __init__(self, port_name=None):
        self.port_name = port_name
        self.active = set()

    def _detect_chord(self):
        if len(self.active) < 3:
            return None
        notes = [pitch.Pitch(midi=n) for n in sorted(self.active)]
        return harmony.chordSymbolFigureFromChord(chord.Chord(notes))

    def run(self):
        try:
            with mido.open_input(self.port_name) as port:
                print("Listening for MIDI messages...")
                for msg in port:
                    if msg.type == "note_on" and msg.velocity > 0:
                        self.active.add(msg.note)
                    elif msg.type in ("note_off", "note_on"):
                        self.active.discard(msg.note)
                    else:
                        continue

                    name = self._detect_chord()
                    if name:
                        print(name)
        except Exception as e:
            raise e
        finally:
            print("Exiting...")