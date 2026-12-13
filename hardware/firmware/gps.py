import time

def convert_coordinate(value, direction):
    if not value:
        return None

    raw = float(value)
    degrees = int(raw / 100)
    minutes = raw - degrees * 100

    result = degrees + minutes / 60

    if direction in ("S", "W"):
        result = -result

    return round(result, 6)


def parse_gps(sentence):
    try:
        if isinstance(sentence, bytes):
            sentence = sentence.decode()

        sentence = sentence.strip()

        if not sentence.startswith("$") or "*" not in sentence:
            return None

        body, checksum = sentence[1:].split("*", 1)

        calculated = 0

        for char in body:
            calculated ^= ord(char)

        if calculated != int(checksum, 16):
            return None

        parts = body.split(",")

        if parts[0][-3:] == "RMC":
            if parts[2] != "A":
                return None

            if parts[4] not in ("N", "S"):
                return None

            if parts[6] not in ("E", "W"):
                return None

            lat = convert_coordinate(parts[3], parts[4])
            lon = convert_coordinate(parts[5], parts[6])

            if lat is None or lon is None:
                return None

            if abs(lat) > 90 or abs(lon) > 180:
                return None

            return (lat, lon)

    except (ValueError, IndexError, UnicodeError):
        return None

    return None


class GPS:
    def __init__(self, uart):
        self.uart = uart
        self.position = None
        self.updated = None
        self.buffer = b""

    def update(self):
        if self.uart.any():
            data = self.uart.read(256)

            if data:
                self.buffer += data

            while b"\n" in self.buffer:
                line, self.buffer = self.buffer.split(b"\n", 1)

                position = parse_gps(line)

                if position is not None:
                    self.position = position
                    self.updated = time.ticks_ms()

            if len(self.buffer) > 1024:
                self.buffer = b""

    def get_position(self):
        if self.updated is None:
            return (None, None)

        if time.ticks_diff(time.ticks_ms(), self.updated) > 30000:
            return (None, None)

        return self.position
