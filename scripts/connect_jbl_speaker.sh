#!/bin/bash
# Quick script to connect JBL Go Essential speaker

echo "=========================================="
echo "Connecting JBL Go Essential Speaker"
echo "=========================================="
echo ""
echo "Make sure your JBL speaker is:"
echo "  1. Turned ON"
echo "  2. In PAIRING MODE (LED flashing rapidly)"
echo ""
read -p "Press Enter when ready..."

bluetoothctl << 'BT'
power on
agent on
default-agent
scan on
BT

echo ""
echo "Scanning for 15 seconds... Look for JBL Go Essential"
sleep 15

bluetoothctl << 'BT'
scan off
devices
BT

echo ""
echo "=========================================="
echo "Found devices above. Look for JBL Go Essential"
echo "Enter the MAC address (format: XX:XX:XX:XX:XX:XX)"
read -p "MAC Address: " MAC

if [ ! -z "$MAC" ]; then
    echo ""
    echo "Pairing and connecting..."
    bluetoothctl << BT
pair $MAC
trust $MAC
connect $MAC
exit
BT
    
    echo ""
    echo "Waiting 5 seconds for connection..."
    sleep 5
    
    echo ""
    echo "Checking connection status..."
    bluetoothctl devices Connected
    
    echo ""
    echo "Checking audio devices..."
    sleep 2
    pactl list short sinks | grep -i bluez || echo "Speaker may take a moment to appear. Try: pactl list short sinks"
else
    echo "No MAC address provided. Exiting."
fi
