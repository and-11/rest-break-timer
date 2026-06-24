# Rest Break Timer

A lightweight rest break timer for Linux systems built with **Python**, **GTK 4**, and **PyStray**. It prompts you to take regular breaks to prevent eye strain and repetitive strain injuries (RSI), featuring a customizable overlay window and system tray integration.

## Features

- **Semi-transparent Overlay**: A distraction-free overlay reminder window using GTK 4.
- **Engaging Breaks**: Random GIF animation support during breaks to keep them interesting.
- **System Tray Integration**: A tray icon showing remaining time before the next break (runs in a separate subprocess to avoid GTK3/GTK4 library conflicts).
- **Sound Alerts**: Optional sound cues using `paplay`.
- **Configurable**: Easily adjust work duration, postpone times, customize reminder text, and toggle sound via a local configuration file.

---

## Installation & Setup

### 1. Install System Dependencies

Depending on your Linux distribution, install the necessary package dependencies:

#### Fedora / Red Hat (DNF)
```bash
sudo dnf install python3-gobject gtk4
```

#### Ubuntu / Debian / Mint (APT)
```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0
```

### 2. Install Python Packages

Install PyStray and Pillow for system tray support:
```bash
python3 -m pip install --user pystray pillow
```

---

## Configuration

Modify `config.json` in the application root directory to customize settings:

```json
{
  "work_interval_minutes": 19,
  "auto_dismiss_seconds": 45,
  "default_postpone_minutes": 15,
  "gif_folder": "assets/gifs",
  "reminder_text": "Time for a break!",
  "sound_enabled": true,
  "sound_file": "assets/sounds/alert.wav"
}
```

### Configuration Options
- `work_interval_minutes`: Time (in minutes) between break reminders.
- `auto_dismiss_seconds`: Time (in seconds) the reminder screen stays visible before automatically dismissing.
- `default_postpone_minutes`: The default duration set in the input box when choosing to postpone.
- `gif_folder`: Folder path (relative to the app) containing `.gif` files to randomly display.
- `reminder_text`: Title text to display on the break reminder window.
- `sound_enabled`: Toggles sound alert on/off.
- `sound_file`: Path to the `.wav` file to play when a break starts.

---

## Running the Application

### Running Manually
To start the application from your terminal, run:
```bash
python3 main.py
```

### Running as a Systemd User Service (Autostart)

To have the break timer start automatically when you log in, you can set it up as a systemd user service:

1. **Create the service directory** (if it doesn't already exist):
   ```bash
   mkdir -p ~/.config/systemd/user
   ```

2. **Create the service file**:
   Create a file named `break-timer.service` in that directory:
   ```bash
   nano ~/.config/systemd/user/break-timer.service
   ```

3. **Paste the following configuration**:
   *(Make sure to replace `/home/.../rest-break-timer` with the absolute path where you cloned this repository.)*
   ```ini
   [Unit]
   Description=Rest Break Timer Service
   After=graphical-session.target

   [Service]
   WorkingDirectory=/home/.../rest-break-timer
   ExecStart=/usr/bin/python3 main.py
   Restart=always
   RestartSec=5

   [Install]
   WantedBy=default.target
   ```

4. **Enable and start the service**:
   ```bash
   systemctl --user daemon-reload
   systemctl --user enable break-timer.service
   systemctl --user start break-timer.service
   ```

5. **Manage the service**:
   - Check status: `systemctl --user status break-timer.service`
   - Stop the service: `systemctl --user stop break-timer.service`
   - Restart the service: `systemctl --user restart break-timer.service`