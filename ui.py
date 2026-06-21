import os
import random
import subprocess
import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk

class ReminderWindow(Gtk.ApplicationWindow):
    def __init__(self, app, config, timer, on_break_taken, on_postpone):
        super().__init__(application=app, title="Break Reminder")
        self.config = config
        self.timer = timer
        self.on_break_taken_cb = on_break_taken
        self.on_postpone_cb = on_postpone

        # Base window settings
        self.set_default_size(400, 450)
        self.set_modal(True)
        self.set_decorated(False) 
        
        # Layout container
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        self.box.set_margin_top(24)
        self.box.set_margin_bottom(24)
        self.box.set_margin_start(24)
        self.box.set_margin_end(24)
        self.set_child(self.box)

        # Reminder Text
        self.label = Gtk.Label(label=self.config.get("reminder_text", "Time for a break!"))
        self.label.add_css_class("title-1")
        self.box.append(self.label)

        # GIF display
        self.picture = Gtk.Picture()
        self.picture.set_vexpand(True) # Takes up remaining vertical space
        self.box.append(self.picture)

        # Controls Container
        controls_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        controls_box.set_halign(Gtk.Align.CENTER)
        self.box.append(controls_box)

        # Postpone Input
        self.spin_button = Gtk.SpinButton()
        adjustment = Gtk.Adjustment(
            value=self.config.get("default_postpone_minutes", 15), 
            lower=1, 
            upper=120, 
            step_increment=1
        )
        self.spin_button.set_adjustment(adjustment)
        controls_box.append(self.spin_button)

        # Postpone Button
        postpone_btn = Gtk.Button(label="Postpone")
        postpone_btn.connect("clicked", self.on_postpone_clicked)
        controls_box.append(postpone_btn)

        # Break Taken Button
        break_btn = Gtk.Button(label="Break Taken")
        break_btn.connect("clicked", self.on_break_taken_clicked)
        break_btn.add_css_class("suggested-action") # Gives it a blue/accent tint in GNOME
        self.box.append(break_btn)

    def show_reminder(self):
        self.load_random_gif()
        self.play_sound()
        self.present()
        print("Just popped up the reminder window. Hope you take that break!")

    def load_random_gif(self):
        # 1. Build an absolute path based on exactly where this Python script lives
        base_dir = os.path.abspath(os.path.dirname(__file__))
        folder = os.path.join(base_dir, self.config.get("gif_folder", "assets/gifs"))
        
        print(f"I am looking for GIFs in this exact folder: {folder}")
        
        if os.path.exists(folder):
            gifs = [f for f in os.listdir(folder) if f.lower().endswith('.gif')]
            if gifs:
                chosen = random.choice(gifs)
                full_path = os.path.join(folder, chosen)
                
                print(f"Awesome, I found a GIF and I am loading: {full_path}")
                
                # 2. Ensure the picture container has a minimum size so it doesn't collapse
                self.picture.set_size_request(200, 200)
                
                # 3. Load the absolute path directly
                self.picture.set_filename(full_path)
                return
            else:
                print("I found the folder, but there are no .gif files inside it.")
        else:
            print("I couldn't find the GIFs folder at all. Double-check the paths!")

            
    def play_sound(self):
        if self.config.get("sound_enabled", False):
            sound_file = self.config.get("sound_file", "")
            if os.path.exists(sound_file):
                subprocess.Popen(['paplay', sound_file])
            else:
                print("I tried to play the sound, but the file is missing.")

    def on_break_taken_clicked(self, button):
        print("Awesome, you took a break!")
        self.hide()
        # Free up memory by clearing the picture
        self.picture.set_filename(None)
        self.on_break_taken_cb()

    def on_postpone_clicked(self, button):
        minutes = self.spin_button.get_value_as_int()
        print(f"No problem, I'll remind you again in {minutes} minutes.")
        self.hide()
        self.picture.set_filename(None)
        self.on_postpone_cb(minutes)