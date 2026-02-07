#!/usr/bin/env python3
import curses
import time
import random
import urllib.request
import urllib.error
import sys
import os
from datetime import datetime

from RPiKeyboardConfig import RPiKeyboardConfig
from font4x5 import FONT_4x5

# Check if running as a service (no terminal)
HEADLESS_MODE = not sys.stdin.isatty()

# =======================
# Glyph config
# =======================
GLYPH_W = 4
GLYPH_H = 5
GLYPH_SPACING = 1          # space between glyphs (columns)
GLYPH_ORIGIN = (0, 5)      # (row, col)
SCROLL_SPEED = 0.12        # seconds per column
AUTO_RANDOMIZE_COLORS = True  # Randomize colors after each scroll cycle

# Some nice colors
# New colors - FG: (86, 240, 250), BG: (214, 240, 80)
# New colors - FG: (16, 248, 227), BG: (144, 248, 80)

# Hard-coded excluded keys (row, col) — oversized / bad aspect keys
EXCLUDED_POSITIONS = {
    # Row 1
    (1, 14), (1, 15),

    # Row 2
    (2, 14), (2, 15),

    # Row 3
    (3, 13), (3, 15),

    # Row 4
    (4, 13), (4, 14), (4, 15),
}


# =======================
# LED colours (HSV)
# =======================
OFF = (0, 0, 0)
TEMP_UPDATE_INTERVAL = 600  # 10 minutes in seconds


def random_color():
    """Generate a random color in HSV format."""
    hue = random.randint(0, 255)
    saturation = random.randint(200, 255)
    value = random.randint(180, 255)
    return (hue, saturation, value)


def complementary_color(color):
    """Generate complementary (opposing) color on the color wheel."""
    hue, sat, val = color
    # Complement is 180 degrees opposite on color wheel (128 in 0-255 range)
    comp_hue = (hue + 128) % 256
    return (comp_hue, sat, 80)  # Background at 20% luminosity


def get_temperature():
    """Fetch current temperature and condition from wttr.in service for Montreal."""
    try:
        # Use wttr.in with simple format - no API key needed
        # %t = temperature, %C = condition
        url = "http://wttr.in/Montreal?format=%t+%C"
        req = urllib.request.Request(
            url,
            headers={'User-Agent': 'curl/7.68.0'}
        )
        with urllib.request.urlopen(req, timeout=5) as response:
            weather_str = response.read().decode('utf-8').strip()
            # wttr.in returns format like "+15°C Partly cloudy" or "-5°C Clear"
            return weather_str.upper()  # Uppercase for LED display consistency
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as e:
        return None


def get_time_string(temperature=None):
    """Get current time and date formatted for display."""
    now = datetime.now()
    
    # Format: "FEB 6   14:23   -5°C" (extra spaces between sections)
    month_str = now.strftime("%b").upper()
    day = now.day
    time_str = now.strftime("%H:%M")
    
    base_str = f"{month_str} {day}   {time_str}"
    if temperature:
        base_str += f"   {temperature}"
    
    return base_str


# =======================
# Utils
# =======================
def blend_hsv(fg, bg, t):
    return tuple(int(bg[i] + (fg[i] - bg[i]) * t) for i in range(3))


def rasterize_glyph(ch: str):
    glyph = FONT_4x5.get(ch.upper())
    if not glyph:
        return {}

    bitmap = {}
    for r, row in enumerate(glyph):
        for c, v in enumerate(row):
            if v == "1":
                bitmap[(r, c)] = 1.0
    return bitmap


def build_string_bitmap(text: str):
    """
    Returns:
      bitmap[(row, col)] = intensity
      total_width
    """
    bitmap = {}
    cursor_x = 0

    for ch in text:
        glyph = rasterize_glyph(ch)
        for (r, c), v in glyph.items():
            bitmap[(r, cursor_x + c)] = v
        cursor_x += GLYPH_W + GLYPH_SPACING

    return bitmap, cursor_x - GLYPH_SPACING


# =======================
# Keyboard helpers
# =======================
def find_esc_position(keyboard):
    keys = keyboard.get_all_keynames(layer=0)
    valid = {tuple(k["position"]) for k in keys}

    for k in keys:
        if k.get("name") in ("KC_ESC", "ESC"):
            return tuple(k["position"]), valid

    rows = [r for r, _ in valid]
    cols = [c for _, c in valid]
    return (min(rows), min(cols)), valid


# =======================
# Main UI
# =======================
def main(stdscr=None):
    kb = RPiKeyboardConfig()
    kb.set_led_direct_effect()
    kb.rgb_clear()
    kb.send_leds()

    cursor_pos, valid_positions = find_esc_position(kb)

    max_col = max(c for (_, c) in valid_positions)

    if not HEADLESS_MODE:
        stdscr.nodelay(True)
        stdscr.keypad(True)
        curses.curs_set(0)

        stdscr.clear()
        stdscr.addstr(
            0, 0,
            "Clock Display | q to quit | SPACE to randomize colors | B to toggle background"
        )

    log_y = 2
    def log(msg):
        nonlocal log_y
        if HEADLESS_MODE:
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}")
        else:
            h, w = stdscr.getmaxyx()
            stdscr.addstr(log_y, 0, " " * (w - 1))
            stdscr.addstr(log_y, 0, msg[:w - 1])
            log_y = 2 if log_y >= 14 else log_y + 1
            stdscr.refresh()

    log(f"Excluded keys: {len(EXCLUDED_POSITIONS)}")

    # Initialize colors (specific startup colors)
    fg_color = (103, 203, 218)
    bg_color = (231, 203, 80)
    bg_enabled = True
    log(f"Initial colors - FG: {fg_color}, BG: {bg_color}")

    # Temperature tracking
    current_temperature = None
    last_temp_fetch = 0
    log("Fetching initial temperature...")
    temp = get_temperature()
    if temp:
        current_temperature = temp
        last_temp_fetch = time.monotonic()
        log(f"Temperature fetched: {temp}")
    else:
        log("Temperature fetch failed")

    string_bitmap = {}
    string_width = 0
    scroll_x = None
    last_scroll = time.monotonic()
    last_frame_positions = set()

    def render_at_offset(offset_x):
        written = set()
        base_r, _ = GLYPH_ORIGIN

        # --- draw full glyph background (4x5 per character) ---
        actual_bg = bg_color if bg_enabled else OFF
        for r in range(GLYPH_H):
            for c in range(string_width):
                col_offset = -1 if r < 2 else 0
                pos = (base_r + r, offset_x + c + col_offset)
                if pos in valid_positions and pos not in EXCLUDED_POSITIONS:
                    kb.set_led_by_matrix(
                        matrix=list(pos),
                        colour=actual_bg
                    )
                    written.add(pos)

        # --- draw foreground glyph pixels ---
        for (r, c), intensity in string_bitmap.items():
            col_offset = -1 if r < 2 else 0
            pos = (base_r + r, offset_x + c + col_offset)
            if pos in valid_positions and pos not in EXCLUDED_POSITIONS:
                colour = blend_hsv(fg_color, actual_bg, intensity)
                kb.set_led_by_matrix(matrix=list(pos), colour=colour)
                written.add(pos)

        # --- clear pixels no longer used ---
        for pos in last_frame_positions - written:
            if pos not in EXCLUDED_POSITIONS:
                kb.set_led_by_matrix(matrix=list(pos), colour=OFF)

        last_frame_positions.clear()
        last_frame_positions.update(written)

        kb.send_leds()

    # Load first time display
    text = get_time_string(current_temperature)
    log(f"Display: {text}")
    string_bitmap, string_width = build_string_bitmap(text)
    scroll_x = max_col + 1

    try:
        while True:
            now = time.monotonic()
            ch = -1
            
            if not HEADLESS_MODE:
                ch = stdscr.getch()

            if ch != -1:
                if ch in (ord("q"), ord("Q")):
                    break
                elif ch == ord(" "):
                    # Randomize colors (complementary)
                    fg_color = random_color()
                    bg_color = complementary_color(fg_color)
                    log(f"New colors - FG: {fg_color}, BG: {bg_color}")
                    # Re-render current frame with new colors
                    render_at_offset(scroll_x)
                elif ch in (ord("b"), ord("B")):
                    # Toggle background
                    bg_enabled = not bg_enabled
                    status = "ON" if bg_enabled else "OFF"
                    log(f"Background toggled: {status}")
                    # Re-render current frame
                    render_at_offset(scroll_x)

            # Check if we need to update temperature (every 10 minutes)
            if now - last_temp_fetch >= TEMP_UPDATE_INTERVAL:
                log("Fetching updated temperature...")
                temp = get_temperature()
                if temp:
                    current_temperature = temp
                    last_temp_fetch = now
                    log(f"Temperature updated: {temp}")
                else:
                    log("Temperature fetch failed, keeping previous value")
                last_temp_fetch = now  # Update time even if failed to avoid repeated attempts

            # Scrolling
            if string_bitmap:
                if now - last_scroll >= SCROLL_SPEED:
                    last_scroll = now
                    scroll_x -= 1
                    render_at_offset(scroll_x)

                    if scroll_x < -string_width:
                        # Randomize colors for next cycle (if enabled)
                        if AUTO_RANDOMIZE_COLORS:
                            fg_color = random_color()
                            bg_color = complementary_color(fg_color)
                            log(f"New cycle colors - FG: {fg_color}, BG: {bg_color}")
                        # Get updated time and restart scroll
                        text = get_time_string(current_temperature)
                        log(f"Display: {text}")
                        string_bitmap, string_width = build_string_bitmap(text)
                        scroll_x = max_col + 1

            time.sleep(0.01)

    finally:
        kb.rgb_clear()
        kb.send_leds()


if __name__ == "__main__":
    if HEADLESS_MODE:
        print("Starting in headless mode (no terminal UI)")
        main()
    else:
        curses.wrapper(main)
