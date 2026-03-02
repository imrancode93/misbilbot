#!/usr/bin/env python3
"""
Helper script to find Bluetooth audio devices for Misbil Bot configuration.
"""

import subprocess
import sys

def list_pulse_sinks():
    """List all PulseAudio sinks."""
    try:
        result = subprocess.run(
            ['pactl', 'list', 'short', 'sinks'],
            capture_output=True,
            text=True,
            check=True
        )
        
        print("=" * 70)
        print("Available PulseAudio Audio Output Devices (Sinks)")
        print("=" * 70)
        
        if not result.stdout.strip():
            print("No sinks found.")
            return []
        
        sinks = []
        for line in result.stdout.strip().split('\n'):
            parts = line.split('\t')
            if len(parts) >= 2:
                sink_id = parts[0]
                sink_name = parts[1]
                sink_description = parts[1] if len(parts) > 1 else "N/A"
                
                # Check if it's a Bluetooth device
                is_bluetooth = 'bluez' in sink_name.lower() or 'bluetooth' in sink_description.lower()
                
                marker = "🎧 [BLUETOOTH]" if is_bluetooth else "   "
                print(f"{marker} ID: {sink_id:3} | Name: {sink_name}")
                
                sinks.append({
                    'id': sink_id,
                    'name': sink_name,
                    'is_bluetooth': is_bluetooth
                })
        
        return sinks
        
    except subprocess.CalledProcessError as e:
        print(f"Error running pactl: {e}")
        return []
    except FileNotFoundError:
        print("pactl not found. Install pulseaudio-utils:")
        print("  sudo apt install pulseaudio-utils")
        return []

def list_sounddevice_outputs():
    """List sounddevice output devices."""
    try:
        import sounddevice as sd
        devices = sd.query_devices()
        
        print("\n" + "=" * 70)
        print("Available SoundDevice Output Devices")
        print("=" * 70)
        
        output_devices = []
        for i, device in enumerate(devices):
            if device['max_output_channels'] > 0:
                is_bluetooth = 'bluez' in device['name'].lower() or 'bluetooth' in device['name'].lower()
                marker = "🎧 [BLUETOOTH]" if is_bluetooth else "   "
                print(f"{marker} [{i:2}] {device['name']}")
                print(f"      Channels: {device['max_output_channels']}, "
                      f"Sample Rate: {device.get('default_samplerate', 'N/A')} Hz")
                
                output_devices.append({
                    'index': i,
                    'name': device['name'],
                    'is_bluetooth': is_bluetooth
                })
        
        return output_devices
        
    except ImportError:
        print("\nsounddevice not available (should be installed)")
        return []
    except Exception as e:
        print(f"\nError listing sounddevice: {e}")
        return []

def get_bluetooth_sinks():
    """Get only Bluetooth sinks."""
    sinks = list_pulse_sinks()
    return [s for s in sinks if s['is_bluetooth']]

def main():
    """Main function."""
    print("Misbil Bot - Bluetooth Speaker Device Finder")
    print("=" * 70)
    print()
    
    # List PulseAudio sinks
    pulse_sinks = list_pulse_sinks()
    
    # List sounddevice outputs
    sd_outputs = list_sounddevice_outputs()
    
    # Find Bluetooth devices
    bluetooth_sinks = get_bluetooth_sinks()
    
    print("\n" + "=" * 70)
    print("Configuration Instructions")
    print("=" * 70)
    
    if bluetooth_sinks:
        print("\n✅ Bluetooth speaker(s) found!")
        print("\nTo use a Bluetooth speaker, add one of these to config.yaml:")
        print("\nOption 1 - Use PulseAudio sink name (recommended):")
        for sink in bluetooth_sinks:
            print(f"  tts:")
            print(f"    output_device: \"{sink['name']}\"  # PulseAudio sink")
        
        print("\nOption 2 - Use device index:")
        bluetooth_sd = [d for d in sd_outputs if d['is_bluetooth']]
        if bluetooth_sd:
            for device in bluetooth_sd:
                print(f"  tts:")
                print(f"    output_device: {device['index']}  # SoundDevice index")
    else:
        print("\n⚠️  No Bluetooth speakers found.")
        print("\nTo connect a Bluetooth speaker:")
        print("  1. Put your speaker in pairing mode")
        print("  2. Run: bash scripts/setup_bluetooth_speaker.sh")
        print("  3. Or manually:")
        print("     bluetoothctl")
        print("     > power on")
        print("     > scan on")
        print("     > pair <MAC_ADDRESS>")
        print("     > connect <MAC_ADDRESS>")
        print("     > exit")
        print("  4. Run this script again to find the device")
    
    print("\n" + "=" * 70)
    print("Current Configuration Check")
    print("=" * 70)
    
    try:
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).parent.parent))
        from misbil_bot.utils.config import load_config
        
        config_path = Path(__file__).parent.parent / "config" / "config.yaml"
        config = load_config(config_path)
        
        current_device = config.get('tts', {}).get('output_device')
        if current_device:
            print(f"\nCurrent TTS output device: {current_device}")
            print("(Restart the bot after changing this setting)")
        else:
            print("\nCurrent TTS output device: None (using system default)")
    
    except Exception as e:
        print(f"\nCould not read config: {e}")

if __name__ == "__main__":
    main()
