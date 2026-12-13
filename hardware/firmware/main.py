from machine import Pin, UART
import time
import json

import config

from gps import GPS
from wifi import WiFi
from alarm import AlarmController
from status_led import StatusLED
from buzzer import Buzzer
from payload import create_alarm


button = Pin(
    config.BUTTON_PIN,
    Pin.IN,
    Pin.PULL_UP
)

uart = UART(
    2,
    baudrate=config.GPS_BAUD,
    rx=config.GPS_RX_PIN,
    tx=config.GPS_TX_PIN
)

gps = GPS(uart)
wifi = WiFi()
led = StatusLED()
buzzer = Buzzer()
alarm = AlarmController()

raw_button = button.value()
stable_button = 1
changed = time.ticks_ms()

started = time.ticks_ms()

print("SafeLink Hardware gestartet")
print("SIMULATION - keine echte Notrufuebertragung")

while True:

    now = time.ticks_ms()

    gps.update()
    wifi.update()
    buzzer.update()

    current = button.value()

    if current != raw_button:
        raw_button = current
        changed = now

    if time.ticks_diff(now, changed) >= config.DEBOUNCE_MS:

        if stable_button != raw_button:

            stable_button = raw_button

            if stable_button == 0:

                elapsed = time.ticks_diff(now, started) // 1000

                result = alarm.press(elapsed)

                if result == "ALARM":

                    lat, lon = gps.get_position()

                    payload = create_alarm(
                        config.DEVICE_ID,
                        lat,
                        lon
                    )

                    print("SIMULIERTER NOTRUF")
                    print(json.dumps(payload))

                    buzzer.beep(300)

                elif result == "WAIT_CANCEL":

                    print("Erneut druecken zum Abbrechen")

                elif result == "CANCEL":

                    print("SIMULIERTER NOTRUFABBRUCH")

                    buzzer.beep(150)

    if not wifi.connected():
        led.update("OFFLINE")

    elif alarm.active:
        led.update("SENDING")

    else:
        led.update("READY")

    time.sleep_ms(20)
