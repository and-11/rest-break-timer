import time
from gi.repository import GLib

class BreakTimer:
    def __init__(self, callback):
        self.callback = callback
        self.target_time = 0
        self.timer_id = None
        self.running = False

    def start(self, minutes):
        self.stop()
        self.target_time = time.time() + (minutes * 60)
        self.running = True
        
        # GLib will call _check_time roughly every 1 second
        self.timer_id = GLib.timeout_add_seconds(1, self._check_time)
        print(f"Alright, I've started the timer for {minutes} minutes. Focus up!")

    def stop(self):
        self.running = False
        if self.timer_id is not None:
            GLib.source_remove(self.timer_id)
            self.timer_id = None

    def _check_time(self):
        if not self.running:
            return False
        
        if time.time() >= self.target_time:
            print("Hey there, the timer just finished!")
            self.stop()
            self.callback()
            return False # Returning False stops the GLib timeout
        
        return True # Returning True keeps the timeout going

    def get_time_remaining_str(self):
        if not self.running:
            return "⏸ Paused"
        remaining = int(self.target_time - time.time())
        if remaining <= 0:
            return "☕ Break time!"
        hours = remaining // 3600
        minutes = (remaining % 3600) // 60
        seconds = remaining % 60
        if hours > 0:
            return f"⏱ Break in {hours}h {minutes:02d}m"
        if minutes > 0:
            return f"⏱ Break in {minutes}m {seconds:02d}s"
        return f"⏱ Break in {seconds}s"