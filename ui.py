import os
import random
import subprocess
import warnings
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib

class ReminderWindow(Gtk.ApplicationWindow):
    def __init__(self, app, config, timer, on_break_taken, on_postpone):
        super().__init__(application=app, title="Break Reminder")
        self.config = config
        self.timer = timer
        self.on_break_taken_cb = on_break_taken
        self.on_postpone_cb = on_postpone

        self._anim = None
        self._anim_iter = None
        self._anim_timer_id = None
        self._dismiss_timer_id = None

        self.set_default_size(400, 450)
        self.set_modal(True)
        self.set_decorated(False)

        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        self.box.set_margin_top(24)
        self.box.set_margin_bottom(24)
        self.box.set_margin_start(24)
        self.box.set_margin_end(24)
        self.set_child(self.box)

        self.label = Gtk.Label(label=self.config.get("reminder_text", "Time for a break!"))
        self.label.add_css_class("title-1")
        self.box.append(self.label)

        self.picture = Gtk.Picture()
        self.picture.set_vexpand(True)
        self.picture.set_size_request(200, 200)
        self.box.append(self.picture)

        controls_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        controls_box.set_halign(Gtk.Align.CENTER)
        self.box.append(controls_box)

        self.spin_button = Gtk.SpinButton()
        adjustment = Gtk.Adjustment(
            value=self.config.get("default_postpone_minutes", 15),
            lower=1,
            upper=120,
            step_increment=1
        )
        self.spin_button.set_adjustment(adjustment)
        controls_box.append(self.spin_button)

        postpone_btn = Gtk.Button(label="Postpone")
        postpone_btn.connect("clicked", self.on_postpone_clicked)
        controls_box.append(postpone_btn)

        break_btn = Gtk.Button(label="Break Taken")
        break_btn.connect("clicked", self.on_break_taken_clicked)
        break_btn.add_css_class("suggested-action")
        self.box.append(break_btn)

    def show_reminder(self):
        self.load_random_gif()
        self.play_sound()
        self.present()
        print("Just popped up the reminder window. Hope you take that break!")
        self._start_dismiss_timer()

    def _start_dismiss_timer(self):
        self._cancel_dismiss_timer()
        seconds = self.config.get("auto_dismiss_seconds", 0)
        if seconds and seconds > 0:
            self._dismiss_timer_id = GLib.timeout_add_seconds(seconds, self._auto_dismiss)

    def _cancel_dismiss_timer(self):
        if self._dismiss_timer_id is not None:
            GLib.source_remove(self._dismiss_timer_id)
            self._dismiss_timer_id = None

    def _auto_dismiss(self):
        self._dismiss_timer_id = None
        print("Auto-dismissing the reminder window.")
        self.hide()
        self._stop_gif_animation()
        self.on_break_taken_cb()
        return False

    def load_random_gif(self):
        base_dir = os.path.abspath(os.path.dirname(__file__))
        folder = os.path.join(base_dir, self.config.get("gif_folder", "assets/gifs"))

        print(f"Looking for GIFs in: {folder}")

        if os.path.exists(folder):
            gifs = [f for f in os.listdir(folder) if f.lower().endswith('.gif')]
            if gifs:
                chosen = random.choice(gifs)
                full_path = os.path.join(folder, chosen)
                print(f"Loading GIF: {full_path}")
                self._start_gif_animation(full_path)
                return
            else:
                print("No .gif files found in the folder.")
        else:
            print(f"GIF folder not found: {folder}")

    def _start_gif_animation(self, path):
        self._stop_gif_animation()
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", DeprecationWarning)
                self._anim = GdkPixbuf.PixbufAnimation.new_from_file(path)
        except Exception as e:
            print(f"Failed to load GIF: {e}")
            return

        self._anim_iter = self._anim.get_iter(None)
        self._show_current_frame()

    def _show_current_frame(self):
        if self._anim_iter is None:
            return
        pixbuf = self._anim_iter.get_pixbuf()
        texture = Gdk.Texture.new_for_pixbuf(pixbuf)
        self.picture.set_paintable(texture)

        delay = self._anim_iter.get_delay_time()
        if delay < 0:
            delay = 100
        self._anim_timer_id = GLib.timeout_add(delay, self._advance_frame)

    def _advance_frame(self):
        if self._anim_iter is None:
            self._anim_timer_id = None
            return False
        self._anim_iter.advance(None)
        self._show_current_frame()
        return False

    def _stop_gif_animation(self):
        if self._anim_timer_id is not None:
            GLib.source_remove(self._anim_timer_id)
            self._anim_timer_id = None
        self._anim_iter = None
        self._anim = None
        self.picture.set_paintable(None)

    def play_sound(self):
        if self.config.get("sound_enabled", False):
            sound_file = self.config.get("sound_file", "")
            if not os.path.isabs(sound_file):
                base_dir = os.path.abspath(os.path.dirname(__file__))
                sound_file = os.path.join(base_dir, sound_file)
            if os.path.exists(sound_file):
                subprocess.Popen(['paplay', sound_file])
            else:
                print(f"Sound file not found: {sound_file}")

    def on_break_taken_clicked(self, button):
        print("Awesome, you took a break!")
        self._cancel_dismiss_timer()
        self.hide()
        self._stop_gif_animation()
        self.on_break_taken_cb()

    def on_postpone_clicked(self, button):
        minutes = self.spin_button.get_value_as_int()
        print(f"No problem, I'll remind you again in {minutes} minutes.")
        self._cancel_dismiss_timer()
        self.hide()
        self._stop_gif_animation()
        self.on_postpone_cb(minutes)
