#!/usr/bin/env python3
"""
Test script to verify wake word detection is working.

This script tests Porcupine wake word detection independently.
"""

import sys
from pathlib import Path
import time

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import sounddevice as sd
import numpy as np
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

try:
    import pvporcupine
    PORCUPINE_AVAILABLE = True
except ImportError:
    PORCUPINE_AVAILABLE = False
    logger.error("Porcupine not available. Install with: pip install pvporcupine")
    sys.exit(1)


def test_wake_word():
    """Test wake word detection."""
    logger.info("=" * 60)
    logger.info("WAKE WORD DETECTION TEST")
    logger.info("=" * 60)
    
    # Load config
    try:
        from misbil_bot.utils.config import load_config
        config_path = Path(__file__).parent.parent / "config" / "config.yaml"
        config = load_config(config_path)
        wake_word_config = config.get('wake_word', {})
    except Exception as e:
        logger.error(f"Failed to load config: {e}")
        return False
    
    keyword_path = wake_word_config.get('keyword_path', None)
    access_key = wake_word_config.get('access_key', None)
    sensitivity = wake_word_config.get('sensitivity', 0.5)
    
    if not access_key:
        logger.error("❌ Porcupine access key not found in config!")
        return False
    
    # Initialize Porcupine
    try:
        logger.info("Initializing Porcupine...")
        kwargs = {
            'access_key': access_key,
            'sensitivities': [sensitivity]
        }
        
        if keyword_path:
            keyword_path_obj = Path(keyword_path).expanduser()
            if not keyword_path_obj.exists():
                logger.error(f"❌ Wake word file not found: {keyword_path_obj}")
                return False
            
            kwargs['keyword_paths'] = [str(keyword_path_obj)]
            logger.info(f"Using custom keyword: {keyword_path_obj}")
        else:
            keyword = wake_word_config.get('keyword', 'jarvis')
            kwargs['keywords'] = [keyword]
            logger.info(f"Using built-in keyword: {keyword}")
        
        porcupine = pvporcupine.create(**kwargs)
        logger.info(f"✅ Porcupine initialized!")
        logger.info(f"   Sample rate: {porcupine.sample_rate} Hz")
        logger.info(f"   Frame length: {porcupine.frame_length} samples")
        logger.info(f"   Sensitivity: {sensitivity}")
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize Porcupine: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Get audio device
    try:
        audio_config = config.get('audio_input', {})
        device_idx = audio_config.get('device', None)
        sample_rate = audio_config.get('sample_rate', 44100)
        
        if device_idx is not None:
            device_info = sd.query_devices(device_idx)
            logger.info(f"Using audio device: {device_idx} - '{device_info['name']}'")
        else:
            device_info = sd.query_devices(kind='input')
            device_idx = device_info['index']
            logger.info(f"Using default input device: '{device_info['name']}'")
        
        # Adjust sample rate if needed
        if device_info.get('default_samplerate', sample_rate) != sample_rate:
            sample_rate = int(device_info.get('default_samplerate', sample_rate))
            logger.info(f"Using device sample rate: {sample_rate} Hz")
        
    except Exception as e:
        logger.error(f"❌ Failed to get audio device: {e}")
        return False
    
    # Check if sample rates match
    if sample_rate != porcupine.sample_rate:
        logger.warning(f"⚠️  Sample rate mismatch!")
        logger.warning(f"   Audio device: {sample_rate} Hz")
        logger.warning(f"   Porcupine: {porcupine.sample_rate} Hz")
        logger.warning(f"   Resampling will be needed")
    
    # Start recording
    frame_length = porcupine.frame_length
    audio_buffer = []
    detection_count = 0
    
    logger.info("\n" + "=" * 60)
    logger.info("LISTENING FOR WAKE WORD...")
    logger.info("=" * 60)
    logger.info(f"Say 'Hey Misbil' (or your configured wake word)")
    logger.info(f"Press Ctrl+C to stop")
    logger.info("")
    
    def audio_callback(indata, frames, time, status):
        nonlocal audio_buffer, detection_count
        
        if status:
            logger.warning(f"Audio status: {status}")
        
        # Convert to mono
        audio_data = indata[:, 0] if indata.shape[1] > 1 else indata.flatten()
        
        # Resample if needed
        if sample_rate != porcupine.sample_rate:
            ratio = porcupine.sample_rate / sample_rate
            num_samples = int(len(audio_data) * ratio)
            indices = np.linspace(0, len(audio_data) - 1, num_samples)
            audio_data = np.interp(indices, np.arange(len(audio_data)), audio_data)
        
        audio_buffer.extend(audio_data)
        
        # Process frames
        while len(audio_buffer) >= frame_length:
            frame_float = np.array(audio_buffer[:frame_length], dtype=np.float32)
            audio_buffer = audio_buffer[frame_length:]
            
            # Convert to int16 PCM
            frame_float = np.clip(frame_float, -1.0, 1.0)
            frame_int16 = (frame_float * 32767).astype(np.int16)
            
            # Detect wake word
            try:
                keyword_index = porcupine.process(frame_int16)
                if keyword_index >= 0:
                    detection_count += 1
                    logger.info(f"🔊 WAKE WORD DETECTED! (#{detection_count})")
            except Exception as e:
                logger.error(f"Error processing frame: {e}")
    
    try:
        with sd.InputStream(
            device=device_idx,
            channels=1,
            samplerate=sample_rate,
            blocksize=1024,
            callback=audio_callback,
            dtype=np.float32
        ):
            logger.info("✅ Audio stream started - listening...")
            while True:
                time.sleep(1)
                if detection_count > 0:
                    logger.info(f"   Detections so far: {detection_count}")
    
    except KeyboardInterrupt:
        logger.info("\n" + "=" * 60)
        logger.info("TEST COMPLETE")
        logger.info("=" * 60)
        if detection_count > 0:
            logger.info(f"✅ Success! Detected wake word {detection_count} time(s)")
        else:
            logger.warning("⚠️  No wake word detections")
            logger.warning("   Try:")
            logger.warning("   1. Speaking louder/closer to microphone")
            logger.warning("   2. Increasing sensitivity in config.yaml")
            logger.warning("   3. Checking microphone is working")
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        porcupine.delete()


if __name__ == "__main__":
    test_wake_word()

