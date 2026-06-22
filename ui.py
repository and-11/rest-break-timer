import os
import random
import subprocess
import warnings
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib

CSS = b"""
.reminder-window {
    background-color: rgba(3, 4, 1, 0.93);
    border-radius: 16px;
}
.reminder-title {
    color: #f2e26f;
    font-size: 19px;
    font-weight: 600;
    letter-spacing: 0.3px;
}
.countdown-label {
    color: rgba(242, 226, 111, 0.5);
    font-size: 12px;
    font-style: italic;
}
.postpone-btn {
    background: none;
    color: rgba(242, 226, 111, 0.5);
    border: none;
    padding: 4px 8px;
    font-size: 13px;
    transition: color 120ms ease;
}
.postpone-btn:hover {
    color: #f2e26f;
    background: none;
}
.spin-btn {
    background-color: #030401;
    color: #f2e26f;
    border-radius: 8px;
    min-width: 58px;
}
spinbutton.spin-btn button {
    min-width: 0;
    min-height: 0;
    padding: 0;
    margin: 0;
    border: none;
    background: none;
    opacity: 0;
    -gtk-icon-size: 0px;
}
"""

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
        self._countdown_timer_id = None
        self._dismiss_at = None

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

        self.set_default_size(400, 480)
        self.set_modal(True)
        self.set_decorated(False)
        self.add_css_class("reminder-window")

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        outer.set_margin_top(32)
        outer.set_margin_bottom(24)
        outer.set_margin_start(32)
        outer.set_margin_end(32)
        self.set_child(outer)

        self.title_label = Gtk.Label(label=self.config.get("reminder_text", "Time for a break!"))
        self.title_label.add_css_class("reminder-title")
        self.title_label.set_wrap(True)
        self.title_label.set_justify(Gtk.Justification.CENTER)
        outer.append(self.title_label)

        self.picture = Gtk.Picture()
        self.picture.set_vexpand(True)
        self.picture.set_size_request(200, 220)
        self.picture.set_margin_top(20)
        self.picture.set_margin_bottom(4)
        outer.append(self.picture)

        self.countdown_label = Gtk.Label(label="")
        self.countdown_label.set_margin_bottom(20)
        outer.append(self.countdown_label)

        postpone_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        postpone_row.set_halign(Gtk.Align.CENTER)

        self.spin_button = Gtk.SpinButton()
        self.spin_button.add_css_class("spin-btn")
        adjustment = Gtk.Adjustment(
            value=self.config.get("default_postpone_minutes", 15),
            lower=1,
            upper=120,
            step_increment=1
        )
        self.spin_button.set_adjustment(adjustment)
        postpone_row.append(self.spin_button)

        postpone_btn = Gtk.Button(label="Postpone")
        postpone_btn.add_css_class("postpone-btn")
        postpone_btn.connect("clicked", self.on_postpone_clicked)
        postpone_row.append(postpone_btn)

        outer.append(postpone_row)

    def show_reminder(self):
        self.load_random_gif()
        self.play_sound()
        self.present()
        self._start_dismiss_timer()

    def _start_dismiss_timer(self):
        self._cancel_dismiss_timer()
        seconds = self.config.get("auto_dismiss_seconds", 0)
        if seconds and seconds > 0:
            import time
            self._dismiss_at = time.time() + seconds
            self._dismiss_timer_id = GLib.timeout_add_seconds(seconds, self._auto_dismiss)
            self._update_countdown()
            self._countdown_timer_id = GLib.timeout_add_seconds(1, self._update_countdown)

    def _update_countdown(self):
        return False

    def _cancel_dismiss_timer(self):
        if self._dismiss_timer_id is not None:
            GLib.source_remove(self._dismiss_timer_id)
            self._dismiss_timer_id = None
        if self._countdown_timer_id is not None:
            GLib.source_remove(self._countdown_timer_id)
            self._countdown_timer_id = None
        self._dismiss_at = None
        self.countdown_label.set_text("")

    def _auto_dismiss(self):
        self._dismiss_timer_id = None
        self.hide()
        self._stop_gif_animation()
        self.play_sound()
        self.on_break_taken_cb()
        return False

    def load_random_gif(self):
        base_dir = os.path.abspath(os.path.dirname(__file__))
        folder = os.path.join(base_dir, self.config.get("gif_folder", "assets/gifs"))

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

    def on_postpone_clicked(self, button):
        minutes = self.spin_button.get_value_as_int()
        print(f"Postponing for {minutes} minutes.")
        self._cancel_dismiss_timer()
        self.hide()
        self._stop_gif_animation()
        self.on_postpone_cb(minutes)
