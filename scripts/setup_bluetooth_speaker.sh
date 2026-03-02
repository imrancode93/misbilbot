#!/bin/bash
# Setup script for connecting Bluetooth speaker to Misbil Bot

echo "=========================================="
echo "Bluetooth Speaker Setup for Misbil Bot"
echo "=========================================="
echo ""

# Check if running as root
if [ "$EUID" -eq 0 ]; then 
   echo "Please run this script as a regular user (not root)"
   exit 1
fi

echo "Step 1: Enable Bluetooth"
sudo systemctl enable bluetooth
sudo systemctl start bluetooth

echo ""
echo "Step 2: Starting Bluetooth control..."
echo "Follow these commands in bluetoothctl:"
echo "  1. Type: power on"
echo "  2. Type: agent on"
echo "  3. Type: default-agent"
echo "  4. Type: scan on"
echo "  5. Wait for your speaker to appear, then type: scan off"
echo "  6. Type: pair <MAC_ADDRESS>"
echo "  7. Type: trust <MAC_ADDRESS>"
echo "  8. Type: connect <MAC_ADDRESS>"
echo "  9. Type: exit"
echo ""
read -p "Press Enter to open bluetoothctl..."

bluetoothctl

echo ""
echo "Step 3: Check PulseAudio devices"
echo "Listing available PulseAudio sinks..."
pactl list short sinks

echo ""
echo "Step 4: Test your Bluetooth speaker"
echo "If your speaker appears above, test it with:"
echo "  paplay --device=<SINK_NAME> /usr/share/sounds/alsa/Front_Left.wav"
echo ""
echo "To find your Bluetooth speaker name, look for entries like:"
echo "  bluez_sink.XX_XX_XX_XX_XX_XX.a2dp_sink"
echo ""
