import network
import time
import config


class WiFi:

    def __init__(self):
        self.wlan = network.WLAN(network.STA_IF)
        self.wlan.active(True)
        self.last_attempt = None

    def update(self):
        if self.wlan.isconnected():
            return

        now = time.ticks_ms()

        if self.last_attempt is not None:
            if time.ticks_diff(now, self.last_attempt) < 15000:
                return

        self.last_attempt = now

        print("WLAN-Verbindung wird aufgebaut")

        try:
            self.wlan.connect(
                config.WIFI_SSID,
                config.WIFI_PASSWORD
            )
        except OSError:
            print("WLAN-Verbindungsfehler")

    def connected(self):
        return self.wlan.isconnected()
