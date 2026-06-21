import sys
import json
import os

# ADD THIS LINE: Force GTK4 to use OpenGL instead of Vulkan to fix Intel rendering bugs
os.environ["GSK_RENDERER"] = "gl"

import gi
gi.require_version('Gtk', '4.0')
# ... rest of your imports ...

from gi.repository import Gtk, Gio, GLib

from timer import BreakTimer
from ui import ReminderWindow
from tray import TrayIcon

class BreakApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="com.github.breakreminder",
                         flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.config = self.load_config()
        self.timer = BreakTimer(self.on_timer_expired)
        self.tray = TrayIcon(self.timer)
        self.window = None

    def load_config(self):
        if os.path.exists("config.json"):
            with open("config.json", "r") as f:
                return json.load(f)
        
        print("I couldn't find a config.json file, so I'm just using the default settings.")
        return {
            "work_interval_minutes": 19,
            "default_postpone_minutes": 15,
            "gif_folder": "assets/gifs",
            "reminder_text": "Time for a break!",
            "sound_enabled": False,
            "sound_file": "assets/sounds/alert.wav"
        }

    def do_activate(self):
        if not self.window:
            self.window = ReminderWindow(
                self, 
                self.config, 
                self.timer, 
                self.on_break_taken, 
                self.on_postpone
            )
            self.tray.start()
            self.start_work_timer()
            
            # Send the updated time to the tray subprocess every second
            GLib.timeout_add_seconds(1, self.update_tray_text)

        self.hold()

    def update_tray_text(self):
        self.tray.update_shared_text()
        return True

    def start_work_timer(self):
        minutes = self.config.get("work_interval_minutes", 19)
        self.timer.start(minutes)

    def on_timer_expired(self):
        self.window.show_reminder()

    def on_break_taken(self):
        self.start_work_timer()

    def on_postpone(self, minutes):
        self.timer.start(minutes)

if __name__ == "__main__":
    print("Starting up the break reminder app. Let's get to work!")
    app = BreakApp()
    app.run(sys.argv)