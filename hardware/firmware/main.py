from machine import Pin
import time
import config
from alarm import AlarmController

button = Pin(config.BUTTON_PIN, Pin.IN, Pin.PULL_UP)
led = Pin(config.LED_PIN, Pin.OUT)

controller = AlarmController()

last_button = 1

print("SafeLink gestartet")

while True:

    current_button = button.value()

    if last_button == 1 and current_button == 0:

        time.sleep_ms(config.DEBOUNCE_MS)

        if button.value() == 0:

            result = controller.press(time.time())

            if result == "ALARM":
                print("SOS NOTRUF AUSGELOEST")
                led.on()

            elif result == "WAIT_CANCEL":
                print("Erneut druecken zum Abbrechen")

            elif result == "CANCEL":
                print("NOTRUF ABGEBROCHEN")
                led.off()

    last_button = current_button

    time.sleep_ms(20)
