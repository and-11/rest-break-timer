import sys
import os
import subprocess

class TrayIcon:
    def __init__(self, timer):
        self.timer = timer
        self.process = None

    def start(self):
        # Launch THIS exact file as a completely standalone Python process
        self.process = subprocess.Popen(
            [sys.executable, __file__, "run_tray_subprocess"],
            stdin=subprocess.PIPE,
            text=True
        )
        print("System tray icon is up and running via a clean subprocess.")

    def update_shared_text(self):
        if self.process and self.process.poll() is None:
            text = self.timer.get_time_remaining_str()
            try:
                # Push the latest time text into the standalone process
                self.process.stdin.write(text + "\n")
                self.process.stdin.flush()
            except BrokenPipeError:
                pass

# --- THE STANDALONE SUBPROCESS LOGIC ---
if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "run_tray_subprocess":
        # Because this runs standalone, it will safely load GTK3 without ever seeing GTK4
        import pystray
        from PIL import Image
        import threading

        current_time_text = "Starting up..."

        def get_time_text(item):
            return current_time_text

        image_path = "assets/icon.png"
        if os.path.exists(image_path):
            image = Image.open(image_path)
        else:
            image = Image.new('RGB', (64, 64), color=(73, 109, 137))

        menu = pystray.Menu(pystray.MenuItem(get_time_text, action=None))
        icon = pystray.Icon("BreakReminder", image, "Break Reminder", menu)

        def read_stdin():
            global current_time_text
            # Block and listen for text piped from the main GTK4 app
            for line in sys.stdin:
                current_time_text = line.strip()
            
            # If the main app closes, sys.stdin closes, so we safely kill the tray icon
            icon.stop()

        # Start listening in a background thread
        listener = threading.Thread(target=read_stdin, daemon=True)
        listener.start()

        # Start the blocking tray icon loop
        icon.run()