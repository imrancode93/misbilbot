# How to Connect JBL Go Essential to Misbil Bot

## Quick Steps

### 1. Connect the Speaker via Bluetooth

Run this script:
```bash
cd /home/misbil/misbil-bot
bash scripts/connect_jbl_speaker.sh
```

Or manually:
```bash
bluetoothctl
> power on
> agent on
> default-agent
> scan on
# Wait 10-15 seconds, look for "JBL Go Essential"
> scan off
> pair <MAC_ADDRESS>
> trust <MAC_ADDRESS>
> connect <MAC_ADDRESS>
> exit
```

### 2. Verify Connection

```bash
# Check if connected
bluetoothctl devices Connected

# Check if it appears in audio system
pactl list short sinks | grep -i bluez

# Or list all sinks
pactl list short sinks
```

### 3. Set Audio Profile (Important!)

Sometimes the speaker connects but isn't in the right audio profile. Set it to A2DP:

```bash
# List Bluetooth cards
pactl list cards | grep -A 5 bluez

# Get the card name (usually bluez_card.XX_XX_XX_XX_XX_XX)
# Then set profile to A2DP:
pactl set-card-profile bluez_card.XX_XX_XX_XX_XX_XX a2dp_sink
```

### 4. Find the Device Name

After connection, run:
```bash
cd /home/misbil/misbil-bot
source venv/bin/activate
python3 scripts/find_bluetooth_device.py
```

This will show you the exact device name to use.

### 5. Update Config

Edit `config/config.yaml`:
```yaml
tts:
  output_device: "bluez_sink.XX_XX_XX_XX_XX_XX.a2dp_sink"  # Use the name from step 4
  sample_rate: 22050
```

### 6. Restart Bot

Stop the bot (Ctrl+C) and restart:
```bash
source venv/bin/activate
python3 -m misbil_bot.main
```

## Troubleshooting

### Speaker not showing in audio system?
1. Make sure it's actually connected: `bluetoothctl devices Connected`
2. Check if PipeWire sees it: `pactl list cards | grep bluez`
3. Set the profile: `pactl set-card-profile <card_name> a2dp_sink`

### Still not working?
Try restarting PipeWire (this will stop audio temporarily):
```bash
systemctl --user restart pipewire
systemctl --user restart pipewire-pulse
```

Then reconnect the speaker.
