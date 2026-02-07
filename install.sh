#!/bin/bash
# Installation script for display-clock system service
# This script sets up the Keyboard.io clock display as a systemd service

set -e  # Exit on any error

echo "========================================"
echo "Display Clock Service Installation"
echo "========================================"
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "Error: This script must be run as root (use sudo)"
    exit 1
fi

# Get the script directory (where this install script is located)
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Check if required files exist
if [ ! -f "$SCRIPT_DIR/display_clock.py" ]; then
    echo "Error: display_clock.py not found in $SCRIPT_DIR"
    exit 1
fi

if [ ! -f "$SCRIPT_DIR/font4x5.py" ]; then
    echo "Error: font4x5.py not found in $SCRIPT_DIR"
    exit 1
fi

echo "Step 1: Creating installation directory..."
mkdir -p /opt/keyboardio
echo "✓ Created /opt/keyboardio"

echo ""
echo "Step 2: Copying files..."
cp "$SCRIPT_DIR/display_clock.py" /opt/keyboardio/
cp "$SCRIPT_DIR/font4x5.py" /opt/keyboardio/
chmod +x /opt/keyboardio/display_clock.py
echo "✓ Copied display_clock.py and font4x5.py"
echo "✓ Made display_clock.py executable"

echo ""
echo "Step 3: Creating systemd service file..."
cat > /etc/systemd/system/display-clock.service << 'EOF'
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
echo "✓ Created /etc/systemd/system/display-clock.service"

echo ""
echo "Step 4: Reloading systemd..."
systemctl daemon-reload
echo "✓ Systemd reloaded"

echo ""
echo "Step 5: Enabling service (auto-start on boot)..."
systemctl enable display-clock.service
echo "✓ Service enabled"

echo ""
echo "Step 6: Starting service..."
systemctl start display-clock.service
echo "✓ Service started"

echo ""
echo "========================================"
echo "Installation Complete!"
echo "========================================"
echo ""

# Wait a moment for service to fully start
sleep 2

echo "Service status:"
systemctl status display-clock.service --no-pager -l

echo ""
echo "Useful commands:"
echo "  View status:    sudo systemctl status display-clock.service"
echo "  View logs:      sudo journalctl -u display-clock.service -f"
echo "  Restart:        sudo systemctl restart display-clock.service"
echo "  Stop:           sudo systemctl stop display-clock.service"
echo ""
echo "See SYSTEM_SERVICE.md for complete documentation"
