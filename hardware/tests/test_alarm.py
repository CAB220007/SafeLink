import unittest
import sys

sys.path.insert(0, "firmware")

from alarm import AlarmController

class AlarmTests(unittest.TestCase):

    def setUp(self):
        self.alarm = AlarmController()

    def test_alarm(self):
        self.assertEqual(self.alarm.press(0), "ALARM")

    def test_active(self):
        self.alarm.press(0)
        self.assertTrue(self.alarm.active)

    def test_single_cancel(self):
        self.alarm.press(0)
        self.assertEqual(self.alarm.press(10), "WAIT_CANCEL")
        self.assertTrue(self.alarm.active)

    def test_double_cancel(self):
        self.alarm.press(0)
        self.alarm.press(10)
        self.assertEqual(self.alarm.press(20), "CANCEL")

    def test_cancel_timeout(self):
        self.alarm.press(0)
        self.alarm.press(10)
        self.assertEqual(self.alarm.press(80), "WAIT_CANCEL")

    def test_new_alarm(self):
        self.alarm.press(0)
        self.alarm.press(10)
        self.alarm.press(20)
        self.assertEqual(self.alarm.press(30), "ALARM")

if __name__ == "__main__":
    unittest.main()
