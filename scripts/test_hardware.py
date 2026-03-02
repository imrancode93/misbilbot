#!/usr/bin/env python3
"""
Hardware test script for Misbil Bot.

Tests all hardware components to verify proper setup.
"""

import sys
import time
import logging
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_audio_input():
    """Test microphone input."""
    logger.info("Testing audio input...")
    try:
        import sounddevice as sd
        
        devices = sd.query_devices()
        logger.info(f"Found {len(devices)} audio devices")
        
        # Try to record
        logger.info("Recording 2 seconds of audio...")
        duration = 2
        sample_rate = 16000
        
        recording = sd.rec(
            int(duration * sample_rate),
            samplerate=sample_rate,
            channels=1,
            dtype='float32'
        )
        sd.wait()
        
        logger.info(f"✓ Audio input working (recorded {len(recording)} samples)")
        return True
        
    except Exception as e:
        logger.error(f"✗ Audio input test failed: {e}")
        return False


def test_audio_output():
    """Test speaker output."""
    logger.info("Testing audio output...")
    try:
        import sounddevice as sd
        import numpy as np
        
        # Generate test tone
        duration = 1
        sample_rate = 22050
        frequency = 440  # A4 note
        
        t = np.linspace(0, duration, int(sample_rate * duration))
        tone = np.sin(2 * np.pi * frequency * t)
        
        logger.info("Playing test tone...")
        sd.play(tone, samplerate=sample_rate)
        sd.wait()
        
        logger.info("✓ Audio output working")
        return True
        
    except Exception as e:
        logger.error(f"✗ Audio output test failed: {e}")
        return False


def test_display():
    """Test display."""
    logger.info("Testing display...")
    try:
        import tkinter as tk
        
        root = tk.Tk()
        root.title("Display Test")
        root.geometry("720x720")
        
        label = tk.Label(
            root,
            text="Display Test\nIf you see this, display is working!",
            font=("Arial", 24),
            justify=tk.CENTER
        )
        label.pack(expand=True)
        
        root.update()
        logger.info("Display window opened. Close it to continue...")
        time.sleep(2)
        
        root.destroy()
        logger.info("✓ Display working")
        return True
        
    except Exception as e:
        logger.error(f"✗ Display test failed: {e}")
        return False


def test_touch():
    """Test touch input."""
    logger.info("Testing touch input...")
    try:
        import os
        
        input_devices = Path('/dev/input').glob('event*')
        devices = list(input_devices)
        
        if devices:
            logger.info(f"Found {len(devices)} input devices")
            logger.info("✓ Touch input devices detected")
            return True
        else:
            logger.warning("No input devices found")
            return False
            
    except Exception as e:
        logger.error(f"✗ Touch input test failed: {e}")
        return False


def test_i2c():
    """Test I2C bus."""
    logger.info("Testing I2C...")
    try:
        import subprocess
        
        result = subprocess.run(
            ['i2cdetect', '-y', '1'],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            logger.info("I2C bus accessible")
            logger.info("I2C devices:")
            logger.info(result.stdout)
            return True
        else:
            logger.warning("I2C test failed (may not be enabled)")
            return False
            
    except Exception as e:
        logger.warning(f"I2C test skipped: {e}")
        return False


def main():
    """Run all hardware tests."""
    logger.info("=" * 50)
    logger.info("Misbil Bot Hardware Test")
    logger.info("=" * 50)
    
    results = {}
    
    results['audio_input'] = test_audio_input()
    time.sleep(1)
    
    results['audio_output'] = test_audio_output()
    time.sleep(1)
    
    results['display'] = test_display()
    time.sleep(1)
    
    results['touch'] = test_touch()
    time.sleep(1)
    
    results['i2c'] = test_i2c()
    
    # Summary
    logger.info("=" * 50)
    logger.info("Test Summary")
    logger.info("=" * 50)
    
    for test_name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        logger.info(f"{test_name:20} {status}")
    
    all_passed = all(results.values())
    
    if all_passed:
        logger.info("\n✓ All tests passed!")
        return 0
    else:
        logger.warning("\n✗ Some tests failed. Check the output above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())

