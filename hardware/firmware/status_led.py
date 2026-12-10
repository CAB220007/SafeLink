import time
from machine import Pin
import config


class StatusLED:

    def __init__(self):
        self.led = Pin(config.LED_PIN, Pin.OUT)

    def update(self, status):

        now = time.ticks_ms()

        if status == "OFFLINE":
            self.led.value((now % 2000) < 500)

        elif status == "READY":
            self.led.value((now % 3000) < 100)

        elif status == "SENDING":
            self.led.value((now % 400) < 200)

        elif status == "ACTIVE":
            self.led.on()

        elif status == "CANCELLED":
            self.led.off()

        elif status == "ERROR":
            self.led.value((now % 150) < 75)

        else:
            self.led.off()
