# Pi 500+ Keyboard Matrix Display

Turn your Raspberry Pi 500+ keyboard backlight into a scrolling dot-matrix display! Perfect for when you have a Pi 500+ with dead HDMI ports and want to repurpose it as a headless server while still having a visual output.

## 🎥 Demo

<!-- INSERT VIDEO HERE -->

## What is this?

This project uses the RPi 500+ keyboard's individual RGB backlit keys as a scrolling LED matrix display. It shows:
- Current time (24-hour format)
- Date (Month + day)
- Live weather from Montreal (fetched from wttr.in every 10 minutes)
- All scrolling continuously with randomizing colors

### Features

- **4×5 bitmap font** rendered across the keyboard matrix
- **Automatic color cycling** — random foreground color with complementary background after each scroll
- **Smart key exclusion** — oversized keys (like Tab, Enter) are automatically excluded for better readability
- **Weather integration** — real-time temperature and conditions from wttr.in (no API key needed)
- **Headless mode** — runs as a systemd service without any terminal
- **Optional curses UI** — interactive mode with color randomization (`SPACE`) and background toggle (`B`)
- **Temperature caching** — fetches weather every 10 minutes to avoid hammering the API

## How it Works

The display uses the `RPiKeyboardConfig` library to control individual key LEDs in HSV color space. Each character in the 4×5 bitmap font is rendered by lighting up specific keys, and the entire message scrolls horizontally across the keyboard.

Colors are automatically randomized after each scroll cycle using HSV color theory — a random foreground hue with a complementary background (180° opposite on the color wheel) at 20% brightness.

## Hardware Requirements

- Raspberry Pi 500+ (even with dead HDMI ports!)
- The keyboard must support individual LED control via RPiKeyboardConfig

## Software Requirements

- Raspberry Pi OS (tested on Bookworm)
- Python 3.7+
- `RPiKeyboardConfig` library

## Installation

### 1. Install Dependencies

```bash
# Install RPiKeyboardConfig (if not already installed)
# Follow instructions at: https://github.com/raspberrypi/keyboard-config
pip3 install RPiKeyboardConfig

# Install required Python packages
sudo apt-get update
sudo apt-get install python3-pip
```

### 2. Clone this Repository

```bash
git clone https://github.com/YOUR_USERNAME/pi500-keyboard-display.git
cd pi500-keyboard-display
```

### 3. Test the Display

Run the display manually with the interactive curses UI:

```bash
python3 display_clock.py
```

**Controls:**
- `q` — quit
- `SPACE` — randomize colors
- `B` — toggle background on/off

### 4. Install as System Service

To run the display automatically on boot as a headless service:

```bash
sudo ./install.sh
```

This will:
- Copy files to `/opt/keyboardio/`
- Create a systemd service at `/etc/systemd/system/display-clock.service`
- Enable and start the service

### 5. Verify Service is Running

```bash
sudo systemctl status display-clock.service
```

Check logs:

```bash
sudo journalctl -u display-clock.service -n 50
```

## Configuration

Edit [display_clock.py](display_clock.py) to customize:

### Display Settings

```python
GLYPH_SPACING = 1          # Space between characters (columns)
SCROLL_SPEED = 0.12        # Seconds per column (lower = faster)
AUTO_RANDOMIZE_COLORS = True  # Randomize colors after each scroll
```

### Weather Location

Change the location in the `get_temperature()` function:

```python
url = "http://wttr.in/YourCity?format=%t+%C"
```

### Excluded Keys

Some keys (oversized ones like Tab, Enter) are excluded for better display quality. Modify `EXCLUDED_POSITIONS` in the script to adjust:

```python
EXCLUDED_POSITIONS = {
    (1, 14), (1, 15),  # Row 1
    (2, 14), (2, 15),  # Row 2
    # ... add more positions as needed
}
```

## Customizing the Message

To change what's displayed, modify the `get_time_string()` function in [display_clock.py](display_clock.py):

```python
def get_time_string(temperature=None):
    now = datetime.now()
    # Customize this format string
    base_str = f"{now.strftime('%b').upper()} {now.day}   {now.strftime('%H:%M')}"
    if temperature:
        base_str += f"   {temperature}"
    return base_str
```

## Service Management

For detailed service management instructions, see [SYSTEM_SERVICE.md](SYSTEM_SERVICE.md).

Quick commands:

```bash
# Start/stop/restart service
sudo systemctl start display-clock.service
sudo systemctl stop display-clock.service
sudo systemctl restart display-clock.service

# View logs
sudo journalctl -u display-clock.service -f

# Uninstall service
sudo ./uninstall.sh
```

## Font

The display uses a custom 4×5 pixel font defined in [font4x5.py](font4x5.py). It includes:
- Digits (0-9)
- Uppercase letters (A-Z)
- Basic symbols (space, dash, colon, degree sign)

Want to add more characters? Edit the `FONT_4x5` dictionary:

```python
"!": ["0010","0010","0010","0000","0010"],
```

Each character is 4 columns × 5 rows, with "1" representing a lit pixel and "0" representing background.

## Troubleshooting

### Display not showing

1. Check if the service is running: `sudo systemctl status display-clock.service`
2. Check logs: `sudo journalctl -u display-clock.service -n 100`
3. Ensure RPiKeyboardConfig is installed correctly
4. Try running manually: `python3 display_clock.py`

### Weather not updating

- The script fetches weather every 10 minutes (600 seconds)
- Check your internet connection
- Verify you can reach wttr.in: `curl "wttr.in/Montreal?format=%t+%C"`
- Check logs for fetch errors: `sudo journalctl -u display-clock.service | grep -i temperature`

### Colors look weird

Adjust the saturation and value ranges in the `random_color()` function:

```python
def random_color():
    hue = random.randint(0, 255)
    saturation = random.randint(200, 255)  # Lower for more pastel
    value = random.randint(180, 255)       # Lower for dimmer colors
    return (hue, saturation, value)
```

## Ideas for Enhancement

- Display system stats (CPU temp, memory usage)
- Show notifications from other services
- Display RSS feed headlines
- Integration with Home Assistant or other smart home systems
- Custom animations on specific events
- WhatsApp control (mentioned in your post — using OpenClaw!)

## License

MIT License - feel free to modify and use this however you'd like!

## Credits

Built using:
- [RPiKeyboardConfig](https://github.com/raspberrypi/keyboard-config) for keyboard LED control
- [wttr.in](https://wttr.in) for weather data
- Inspired by having a Pi 500+ with dead HDMI ports and wanting to make the best of it!

## Contributing

Pull requests welcome! If you add cool features or improve the font, please share.

---

**Note:** This project is designed for the Raspberry Pi 500+ keyboard. Other keyboards with RGB backlighting may work if they support RPiKeyboardConfig, but key positions may need adjustment.
