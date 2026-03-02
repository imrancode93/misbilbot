# Audio Device Configuration

## Current Setup

### Input Device (Microphone)
- **Device Index**: `2`
- **Device Name**: `USB PnP Sound Device: Audio (hw:3,0)`
- **Type**: USB Microphone
- **Channels**: 1 (mono)
- **Sample Rate**: 44100 Hz
- **Status**: ✅ **WORKING** (tested and verified)

### Output Device (Speaker)
- **Device Index**: `1`
- **Device Name**: `bcm2835 Headphones: - (hw:2,0)`
- **Type**: Raspberry Pi audio output (for PAM8403 amplifier)
- **Channels**: 8
- **Sample Rate**: 44100 Hz
- **Status**: ✅ **CONFIGURED**

## Configuration Files

### `config/config.yaml`
```yaml
audio_input:
  device: 2               # USB PnP Sound Device
  sample_rate: 44100       # Auto-detected from device
  channels: 1

tts:
  output_device: 1         # bcm2835 Headphones (PAM8403)
  sample_rate: 22050
```

## Available Devices

### Input Devices (Microphones)
- `[2]` USB PnP Sound Device: Audio (hw:3,0) - **USED** ✅
- `[8]` pulse (32 channels)
- `[12]` default (32 channels)

### Output Devices (Speakers)
- `[0]` vc4-hdmi-0: MAI PCM i2s-hifi-0 (hw:0,0) - HDMI audio
- `[1]` bcm2835 Headphones: - (hw:2,0) - **USED** ✅ (PAM8403 amplifier)
- `[8]` pulse (32 channels)
- `[12]` default (32 channels)

## Testing

Run the audio device test script:
```bash
./scripts/test_audio_devices.py
```

This will:
1. List all available audio devices
2. Verify configuration matches available devices
3. Test USB microphone recording (3 seconds)
4. Test speaker output (optional)

## Troubleshooting

### If USB microphone not detected:
1. Check USB connection: `lsusb | grep -i audio`
2. Check ALSA devices: `arecord -l`
3. Verify device index: `python3 -c "import sounddevice as sd; print(sd.query_devices())"`

### If wrong device selected:
1. List devices: `python3 -c "import sounddevice as sd; [print(f'{i}: {d[\"name\"]}') for i, d in enumerate(sd.query_devices())]"`
2. Update `config/config.yaml` with correct device index
3. Restart the bot

### If audio levels are too low/high:
- USB microphone levels are controlled by ALSA mixer
- Check levels: `alsamixer`
- Select USB device: Press F6, select USB device
- Adjust capture/input levels

## Hardware Connections

1. **USB Microphone**: Connected to USB port on Raspberry Pi 5
2. **PAM8403 Amplifier**: Connected to GPIO pins (I2S audio)
   - Connected to `bcm2835 Headphones` output (device 1)
   - Powers external speaker

## Notes

- The USB microphone uses 44100 Hz sample rate (auto-detected)
- Audio is resampled to 16000 Hz for Whisper STT
- Audio is resampled to 22050 Hz for Piper TTS output
- All resampling is handled automatically by the modules

