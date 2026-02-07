# Display Clock System Service

This document describes how the `display_clock.py` service is set up and managed. For general setup instructions, see the main [README.md](README.md).

## Quick Install/Uninstall

### Install the service
```bash
sudo ./install.sh
```

This installs the display as a systemd service that starts automatically on boot.

### Uninstall the service
```bash
sudo ./uninstall.sh
```

This stops the service, disables it from starting on boot, and removes the service files.

---

## Installation Location

- **Script files:** `/opt/keyboardio/`
  - `display_clock.py` - Main clock display script
  - `font4x5.py` - Font definitions for LED display
  
- **Service file:** `/etc/systemd/system/display-clock.service`

## Initial Setup (Already Completed)

```bash
# Create directory and copy files
sudo mkdir -p /opt/keyboardio
sudo cp /home/gabi/code/keyboardio/display_clock.py /opt/keyboardio/
sudo cp /home/gabi/code/keyboardio/font4x5.py /opt/keyboardio/
sudo chmod +x /opt/keyboardio/display_clock.py

# Create systemd service file
sudo tee /etc/systemd/system/display-clock.service > /dev/null << 'EOF'
[Unit]
Description=Keyboard.io Clock Display
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/keyboardio
ExecStart=/usr/bin/python3 /opt/keyboardio/display_clock.py
Restart=on-failure
RestartSec=5s
StandardOutput=journal
StandardError=journal
Environment="PYTHONUNBUFFERED=1"

[Install]
WantedBy=multi-user.target
EOF

# Enable and start the service
sudo systemctl daemon-reload
sudo systemctl enable display-clock.service
sudo systemctl start display-clock.service
```

## Service Management Commands

### Check service status
```bash
sudo systemctl status display-clock.service
```

### Start the service
```bash
sudo systemctl start display-clock.service
```

### Stop the service
```bash
sudo systemctl stop display-clock.service
```

### Restart the service
```bash
sudo systemctl restart display-clock.service
```

### Enable service (start on boot)
```bash
sudo systemctl enable display-clock.service
```

### Disable service (don't start on boot)
```bash
sudo systemctl disable display-clock.service
```

### View service logs
```bash
# View recent logs
sudo journalctl -u display-clock.service -n 50

# Follow logs in real-time
sudo journalctl -u display-clock.service -f

# View logs since last boot
sudo journalctl -u display-clock.service -b
```

## Updating the Script

After making changes to the script in your development directory:

```bash
# Copy the updated file
sudo cp /home/gabi/code/keyboardio/display_clock.py /opt/keyboardio/

# Restart the service to use the new version
sudo systemctl restart display-clock.service

# Check that it's running properly
sudo systemctl status display-clock.service
```

## Configuration

The script is configured with:
- **Location:** Montreal (for weather)
- **Temperature updates:** Every 10 minutes
- **Auto color randomization:** Enabled (changes colors after each scroll cycle)
- **Foreground/Background:** Complementary (opposing) colors

To change these settings, edit `/opt/keyboardio/display_clock.py` and restart the service.

## Headless Mode

The script automatically detects if it's running in a terminal or as a service:
- **With terminal (interactive):** Shows curses UI with logs, accepts keyboard input (q to quit, SPACE to randomize colors, B to toggle background)
- **Headless (service):** Runs without UI, logs to systemd journal, auto-randomizes colors on each cycle

## Dependencies

- **Python package:** `RPiKeyboardConfig` (must be installed via pip)
- **System requirement:** Network access for temperature fetching
- **Hardware:** Keyboard.io keyboard with LED support

## Troubleshooting

### Service won't start
```bash
# Check the logs for errors
sudo journalctl -u display-clock.service -n 50

# Common issues:
# - Missing RPiKeyboardConfig library: sudo pip3 install RPiKeyboardConfig
# - Permission issues: Service runs as root
# - Hardware not detected: Check keyboard connection
```

### Temperature not updating
```bash
# Check if network is available
ping -c 1 wttr.in

# View logs to see fetch attempts
sudo journalctl -u display-clock.service -f | grep -i temp
```

### Service keeps restarting
```bash
# View the error messages
sudo journalctl -u display-clock.service -n 100

# If there's a Python error, fix the script and update:
sudo cp /home/gabi/code/keyboardio/display_clock.py /opt/keyboardio/
sudo systemctl restart display-clock.service
```

## Uninstalling

To completely remove the service:

```bash
# Stop and disable the service
sudo systemctl stop display-clock.service
sudo systemctl disable display-clock.service

# Remove service file
sudo rm /etc/systemd/system/display-clock.service

# Reload systemd
sudo systemctl daemon-reload

# Optionally remove the script files
sudo rm -rf /opt/keyboardio
```
