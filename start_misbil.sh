#!/bin/bash
# Startup script for Misbil Bot

cd "$(dirname "$0")"

# Try to auto-connect known Bluetooth speaker (JBL GO 2) if available
BT_MAC="30:C0:1B:6B:49:07"
if command -v bluetoothctl >/dev/null 2>&1; then
  echo "Checking Bluetooth speaker $BT_MAC..."
  # Only attempt connect if device is known
  if bluetoothctl devices | grep -q "$BT_MAC"; then
    # Trust the device and try to connect in the background
    bluetoothctl trust "$BT_MAC" >/dev/null 2>&1 || true
    bluetoothctl connect "$BT_MAC" >/dev/null 2>&1 || true
  fi
fi

# Activate virtual environment
source venv/bin/activate

# Set DISPLAY for tkinter
export DISPLAY=:0

# Run the bot
python -m misbil_bot.main

