import mido


class Reharm:
    def __init__(self, port_name=None):
        self.port_name = port_name

    def run(self):
        with mido.open_input(self.port_name) as port:
            print("Listening for MIDI messages...")
            for message in port:
                print(message)
