#!/usr/bin/env python3
"""
Test script to verify audio device configuration for Misbil Bot.

Tests USB microphone input and speaker output.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import sounddevice as sd
import numpy as np
import logging

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)


def list_devices():
    """List all available audio devices."""
    logger.info("=" * 60)
    logger.info("AVAILABLE AUDIO DEVICES")
    logger.info("=" * 60)
    
    devices = sd.query_devices()
    input_devices = []
    output_devices = []
    
    for i, device in enumerate(devices):
        name = device['name']
        in_ch = device['max_input_channels']
        out_ch = device['max_output_channels']
        sr = device.get('default_samplerate', 'N/A')
        
        logger.info(f"Device {i}: {name}")
        logger.info(f"  Input channels: {in_ch}, Output channels: {out_ch}, Sample rate: {sr}")
        
        if in_ch > 0:
            input_devices.append((i, name, in_ch, sr))
        if out_ch > 0:
            output_devices.append((i, name, out_ch, sr))
    
    logger.info("\n" + "=" * 60)
    logger.info("INPUT DEVICES (Microphones)")
    logger.info("=" * 60)
    for idx, name, channels, sr in input_devices:
        logger.info(f"  [{idx}] {name} ({channels} channels, {sr} Hz)")
    
    logger.info("\n" + "=" * 60)
    logger.info("OUTPUT DEVICES (Speakers)")
    logger.info("=" * 60)
    for idx, name, channels, sr in output_devices:
        logger.info(f"  [{idx}] {name} ({channels} channels, {sr} Hz)")
    
    return input_devices, output_devices


def test_input_device(device_idx, duration=3):
    """Test recording from specified input device."""
    logger.info("\n" + "=" * 60)
    logger.info(f"TESTING INPUT DEVICE {device_idx}")
    logger.info("=" * 60)
    
    try:
        device_info = sd.query_devices(device_idx)
        device_name = device_info['name']
        sample_rate = int(device_info.get('default_samplerate', 44100))
        channels = device_info['max_input_channels']
        
        logger.info(f"Device: {device_name}")
        logger.info(f"Sample rate: {sample_rate} Hz")
        logger.info(f"Channels: {channels}")
        logger.info(f"Recording for {duration} seconds...")
        logger.info("🎤 SPEAK NOW!")
        
        # Record audio
        recording = sd.rec(
            int(duration * sample_rate),
            samplerate=sample_rate,
            channels=1,
            device=device_idx,
            dtype='float32'
        )
        sd.wait()
        
        # Analyze recording
        max_amplitude = np.abs(recording).max()
        rms = np.sqrt(np.mean(recording**2))
        
        logger.info(f"\n✅ Recording complete!")
        logger.info(f"   Max amplitude: {max_amplitude:.4f}")
        logger.info(f"   RMS level: {rms:.4f}")
        
        if max_amplitude < 0.01:
            logger.warning("⚠️  Very low audio level - check microphone connection!")
        elif max_amplitude > 0.9:
            logger.warning("⚠️  Audio may be clipping - reduce input volume")
        else:
            logger.info("✅ Audio levels look good!")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to test input device: {e}")
        return False


def test_output_device(device_idx, duration=1):
    """Test playback on specified output device."""
    logger.info("\n" + "=" * 60)
    logger.info(f"TESTING OUTPUT DEVICE {device_idx}")
    logger.info("=" * 60)
    
    try:
        device_info = sd.query_devices(device_idx)
        device_name = device_info['name']
        sample_rate = int(device_info.get('default_samplerate', 44100))
        
        logger.info(f"Device: {device_name}")
        logger.info(f"Sample rate: {sample_rate} Hz")
        logger.info(f"Playing test tone for {duration} seconds...")
        
        # Generate test tone (440 Hz)
        t = np.linspace(0, duration, int(sample_rate * duration))
        tone = np.sin(2 * np.pi * 440 * t).astype(np.float32)
        
        # Play tone
        sd.play(tone, samplerate=sample_rate, device=device_idx)
        sd.wait()
        
        logger.info("✅ Test tone played successfully!")
        logger.info("   Did you hear a beep?")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to test output device: {e}")
        return False


def verify_config():
    """Verify current configuration matches available devices."""
    logger.info("\n" + "=" * 60)
    logger.info("VERIFYING CONFIGURATION")
    logger.info("=" * 60)
    
    try:
        from misbil_bot.utils.config import load_config
        
        config_path = Path(__file__).parent.parent / "config" / "config.yaml"
        config = load_config(config_path)
        
        input_device_idx = config.get('audio_input', {}).get('device', None)
        output_device_idx = config.get('tts', {}).get('output_device', None)
        
        logger.info(f"Config input device: {input_device_idx}")
        logger.info(f"Config output device: {output_device_idx}")
        
        if input_device_idx is not None:
            try:
                device_info = sd.query_devices(input_device_idx)
                logger.info(f"✅ Input device {input_device_idx}: {device_info['name']}")
                if device_info['max_input_channels'] == 0:
                    logger.error(f"❌ Device {input_device_idx} has no input channels!")
            except Exception as e:
                logger.error(f"❌ Input device {input_device_idx} not found: {e}")
        
        if output_device_idx is not None:
            try:
                device_info = sd.query_devices(output_device_idx)
                logger.info(f"✅ Output device {output_device_idx}: {device_info['name']}")
                if device_info['max_output_channels'] == 0:
                    logger.error(f"❌ Device {output_device_idx} has no output channels!")
            except Exception as e:
                logger.error(f"❌ Output device {output_device_idx} not found: {e}")
        
    except Exception as e:
        logger.error(f"Failed to verify config: {e}")


def main():
    """Main test function."""
    logger.info("Misbil Bot Audio Device Test")
    logger.info("=" * 60)
    
    # List all devices
    input_devices, output_devices = list_devices()
    
    # Verify configuration
    verify_config()
    
    # Test configured devices
    try:
        from misbil_bot.utils.config import load_config
        config_path = Path(__file__).parent.parent / "config" / "config.yaml"
        config = load_config(config_path)
        
        input_device_idx = config.get('audio_input', {}).get('device', None)
        output_device_idx = config.get('tts', {}).get('output_device', None)
        
        if input_device_idx is not None:
            logger.info("\n" + "=" * 60)
            logger.info("TESTING CONFIGURED DEVICES")
            logger.info("=" * 60)
            
            # Test input
            if test_input_device(input_device_idx, duration=3):
                logger.info("\n✅ USB Microphone test PASSED")
            else:
                logger.error("\n❌ USB Microphone test FAILED")
            
            # Test output
            if output_device_idx is not None:
                input("Press Enter to test speaker output...")
                if test_output_device(output_device_idx, duration=1):
                    logger.info("\n✅ Speaker output test PASSED")
                else:
                    logger.error("\n❌ Speaker output test FAILED")
        else:
            logger.warning("No input device configured in config.yaml")
    
    except Exception as e:
        logger.error(f"Error during testing: {e}")
        import traceback
        traceback.print_exc()
    
    logger.info("\n" + "=" * 60)
    logger.info("TEST COMPLETE")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()

