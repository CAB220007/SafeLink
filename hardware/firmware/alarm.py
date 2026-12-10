class AlarmController:

    def __init__(self):
        self.active = False
        self.cancel_start = None

    def press(self, now):

        if not self.active:
            self.active = True
            return "ALARM"

        if self.cancel_start is None:
            self.cancel_start = now
            return "WAIT_CANCEL"

        if now - self.cancel_start <= 60:
            self.active = False
            self.cancel_start = None
            return "CANCEL"

        self.cancel_start = now
        return "WAIT_CANCEL"
