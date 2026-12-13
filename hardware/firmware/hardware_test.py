from machine import Pin, UART
import time
import config

button = Pin(config.BUTTON_PIN, Pin.IN, Pin.PULL_UP)
led = Pin(config.LED_PIN, Pin.OUT)

gps = UART(
    2,
    baudrate=config.GPS_BAUD,
    rx=config.GPS_RX_PIN,
    tx=config.GPS_TX_PIN
)

print("SafeLink Hardware-Test gestartet")

while True:

    if button.value() == 0:
        led.on()
        print("SOS-Taster gedrueckt")
    else:
        led.off()

    if gps.any():
        data = gps.readline()

        if data:
            print("GPS:", data)

    time.sleep_ms(100)
