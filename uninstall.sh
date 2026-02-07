#!/bin/bash
# Uninstallation script for display-clock system service
# This script removes the Keyboard.io clock display service

set -e  # Exit on any error

echo "========================================"
echo "Display Clock Service Uninstallation"
echo "========================================"
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "Error: This script must be run as root (use sudo)"
    exit 1
fi

echo "Step 1: Stopping service..."
if systemctl is-active --quiet display-clock.service; then
    systemctl stop display-clock.service
    echo "✓ Service stopped"
else
    echo "✓ Service was not running"
fi

echo ""
echo "Step 2: Disabling service..."
if systemctl is-enabled --quiet display-clock.service; then
    systemctl disable display-clock.service
    echo "✓ Service disabled"
else
    echo "✓ Service was not enabled"
fi

echo ""
echo "Step 3: Removing service file..."
if [ -f /etc/systemd/system/display-clock.service ]; then
    rm /etc/systemd/system/display-clock.service
    echo "✓ Removed /etc/systemd/system/display-clock.service"
else
    echo "✓ Service file was already removed"
fi

echo ""
echo "Step 4: Reloading systemd..."
systemctl daemon-reload
echo "✓ Systemd reloaded"

echo ""
read -p "Remove installation directory /opt/keyboardio? (y/N): " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    if [ -d /opt/keyboardio ]; then
        rm -rf /opt/keyboardio
        echo "✓ Removed /opt/keyboardio"
    else
        echo "✓ Directory was already removed"
    fi
else
    echo "✓ Kept /opt/keyboardio directory"
fi

echo ""
echo "========================================"
echo "Uninstallation Complete!"
echo "========================================"
