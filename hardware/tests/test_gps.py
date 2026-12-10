import unittest
import sys

sys.path.insert(0, "firmware")

from gps import convert_coordinate, parse_gps
from payload import create_alarm


class GPSTests(unittest.TestCase):

    def test_north(self):
        self.assertAlmostEqual(
            convert_coordinate("4807.038", "N"),
            48.1173
        )

    def test_south(self):
        self.assertAlmostEqual(
            convert_coordinate("4807.038", "S"),
            -48.1173
        )

    def test_east(self):
        self.assertAlmostEqual(
            convert_coordinate("01131.000", "E"),
            11.516667
        )

    def test_valid_gps(self):
        position = parse_gps(
            "$GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W*6A"
        )

        self.assertIsNotNone(position)

    def test_invalid_gps(self):
        self.assertIsNone(parse_gps("INVALID"))

    def test_payload_without_gps(self):
        result = create_alarm("ESP32-001")

        self.assertIsNone(result["breitengrad"])
        self.assertIsNone(result["laengengrad"])

    def test_payload_with_gps(self):
        result = create_alarm("ESP32-001", 48.2, 16.3)

        self.assertEqual(result["breitengrad"], 48.2)
        self.assertEqual(result["laengengrad"], 16.3)


if __name__ == "__main__":
    unittest.main()
