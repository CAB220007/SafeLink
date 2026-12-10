from machine import Pin
import config
import time


class Buzzer:

    def __init__(self):
        self.pin = Pin(config.BUZZER_PIN, Pin.OUT)
        self.pin.off()
        self.until = None

    def beep(self, duration=150):
        self.pin.on()
        self.until = time.ticks_add(
            time.ticks_ms(), duration
        )

    def update(self):
        if self.until is not None:
            if time.ticks_diff(time.ticks_ms(), self.until) >= 0:
                self.pin.off()
                self.until = None
