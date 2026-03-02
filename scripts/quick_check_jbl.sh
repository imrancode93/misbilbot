#!/bin/bash
echo "=== JBL Go Essential Connection Check ==="
echo ""

echo "1. Checking Bluetooth connection..."
CONNECTED=$(bluetoothctl devices Connected 2>/dev/null | grep -i "jbl\|go")
if [ -z "$CONNECTED" ]; then
    echo "   ❌ JBL speaker not connected"
    echo "   Run: bash scripts/connect_jbl_speaker.sh"
else
    echo "   ✅ Found: $CONNECTED"
fi

echo ""
echo "2. Checking audio system..."
BLUEZ_SINK=$(pactl list short sinks 2>/dev/null | grep -i bluez)
if [ -z "$BLUEZ_SINK" ]; then
    echo "   ⚠️  No Bluetooth audio sink found"
    echo ""
    echo "   Checking Bluetooth cards..."
    BLUEZ_CARD=$(pactl list cards 2>/dev/null | grep -i "name.*bluez" | head -1)
    if [ -z "$BLUEZ_CARD" ]; then
        echo "   ❌ No Bluetooth card found - speaker may not be properly connected"
    else
        echo "   Found card: $BLUEZ_CARD"
        echo ""
        echo "   Try setting A2DP profile:"
        CARD_NAME=$(echo "$BLUEZ_CARD" | awk '{print $2}')
        echo "   pactl set-card-profile $CARD_NAME a2dp_sink"
    fi
else
    echo "   ✅ Found Bluetooth sink:"
    echo "   $BLUEZ_SINK"
    SINK_NAME=$(echo "$BLUEZ_SINK" | awk '{print $2}')
    echo ""
    echo "   📝 Add this to config/config.yaml:"
    echo "   tts:"
    echo "     output_device: \"$SINK_NAME\""
fi

echo ""
echo "3. Testing audio..."
if [ ! -z "$BLUEZ_SINK" ]; then
    SINK_NAME=$(echo "$BLUEZ_SINK" | awk '{print $2}')
    echo "   Testing with: $SINK_NAME"
    echo "   (You should hear a beep if speaker is working)"
    paplay --device="$SINK_NAME" /usr/share/sounds/alsa/Front_Left.wav 2>/dev/null && echo "   ✅ Audio test successful!" || echo "   ❌ Audio test failed"
fi

echo ""
echo "=== Check Complete ==="
