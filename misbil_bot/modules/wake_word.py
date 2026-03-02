"""
Wake Word Detection Module - Detects activation phrase.
"""

import asyncio
import logging
import numpy as np
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    import pvporcupine
    PORCUPINE_AVAILABLE = True
except ImportError:
    PORCUPINE_AVAILABLE = False
    logger.warning("Porcupine not available. Install with: pip install pvporcupine")

from misbil_bot.modules.base import BaseModule


class WakeWordModule(BaseModule):
    """Wake word detection module."""
    
    def __init__(self, config: dict, event_bus):
        """Initialize wake word module.
        
        Config options:
            keyword_path: Path to Porcupine keyword file (.ppn)
            keyword: Built-in keyword name (jarvis, hey barista, etc.)
            access_key: Porcupine access key (if required)
            sensitivity: Detection sensitivity (0.0-1.0, default: 0.5)
        """
        super().__init__(config, event_bus)
        self.keyword_path = config.get('keyword_path', None)
        self.keyword = config.get('keyword', 'jarvis')  # Default built-in keyword
        self.access_key = config.get('access_key', None)
        self.sensitivity = config.get('sensitivity', 0.5)
        
        self.porcupine = None
        self._task = None
        self.audio_buffer = []  # Audio buffer for wake word detection
    
    async def initialize(self):
        """Initialize wake word detector."""
        if not PORCUPINE_AVAILABLE:
            logger.warning("Porcupine not available. Wake word detection disabled.")
            self.initialized = True
            return
        
        if not self.access_key:
            logger.warning("Porcupine access key not provided. Wake word detection disabled.")
            logger.info("To enable wake word detection, get a free access key from: https://console.picovoice.ai/")
            self.initialized = True
            return
        
        # Initialize audio buffer early
        self.audio_buffer = []
        self._process_audio_handler = None  # Store handler reference
        
        try:
            # Initialize Porcupine
            kwargs = {
                'access_key': self.access_key,
                'sensitivities': [self.sensitivity]
            }
            
            if self.keyword_path:
                # Use custom keyword file (for "hey misbil" or other custom wake words)
                keyword_path = Path(self.keyword_path).expanduser()
                if not keyword_path.exists():
                    raise FileNotFoundError(f"Wake word file not found: {keyword_path}")
                
                keyword_paths = [str(keyword_path)]
                kwargs['keyword_paths'] = keyword_paths
                logger.info(f"Using custom keyword file: {keyword_path}")
                logger.info(f"  File exists: {keyword_path.exists()}, Size: {keyword_path.stat().st_size} bytes")
            else:
                # Use built-in keyword
                # Available: porcupine, jarvis, hey barista, hey google, hey siri, alexa, computer, etc.
                kwargs['keywords'] = [self.keyword]
                logger.info(f"Using built-in keyword: {self.keyword}")
            
            logger.info(f"Initializing Porcupine with sensitivity: {self.sensitivity}")
            self.porcupine = pvporcupine.create(**kwargs)
            
            logger.info(f"✅ Wake word detector initialized successfully!")
            logger.info(f"  Sample rate: {self.porcupine.sample_rate} Hz")
            logger.info(f"  Frame length: {self.porcupine.frame_length} samples")
            logger.info(f"  Sensitivity: {self.sensitivity}")
            
            # Set up audio processing handler early (before audio starts)
            self._setup_audio_handler()
            
            self.initialized = True
            
        except Exception as e:
            logger.error(f"Failed to initialize wake word detector: {e}", exc_info=True)
            logger.warning("Wake word detection will be disabled")
            self.porcupine = None
            self.initialized = True
    
    async def start(self):
        """Start wake word detection."""
        # Set running flag (don't call super().start() as it has an infinite loop)
        self.running = True
        logger.info(f"{self.__class__.__name__} started")
        
        if self.porcupine:
            await self._detection_loop()
        else:
            logger.warning("Wake word detection not started (Porcupine unavailable)")
            # Keep running even if Porcupine is unavailable
            while self.running:
                await asyncio.sleep(1.0)
    
    def _setup_audio_handler(self):
        """Set up audio processing handler (called during initialization)."""
        if not self.porcupine:
            return
        
        frame_length = self.porcupine.frame_length
        sample_rate = self.porcupine.sample_rate
        
        audio_chunk_count = [0]  # Use list to allow modification in nested function
        
        def process_audio(event_data):
            audio_bytes = event_data.get('audio')
            event_sample_rate = event_data.get('sample_rate', sample_rate)
            
            if audio_bytes:
                audio_chunk_count[0] += 1
                # Convert bytes to float32 array
                audio_array = np.frombuffer(audio_bytes, dtype=np.float32)
                
                # Resample if sample rate doesn't match Porcupine's expected rate
                if event_sample_rate != sample_rate:
                    # Simple decimation/interpolation
                    ratio = sample_rate / event_sample_rate
                    num_samples = int(len(audio_array) * ratio)
                    # Use linear interpolation for resampling
                    indices = np.linspace(0, len(audio_array) - 1, num_samples)
                    audio_array = np.interp(indices, np.arange(len(audio_array)), audio_array)
                
                self.audio_buffer.extend(audio_array)
                
                # Process when we have enough samples
                while len(self.audio_buffer) >= frame_length:
                    frame_float = np.array(self.audio_buffer[:frame_length], dtype=np.float32)
                    self.audio_buffer = self.audio_buffer[frame_length:]
                    
                    # Convert float32 (-1.0 to 1.0) to int16 PCM for Porcupine
                    # Clamp values to [-1.0, 1.0] range
                    frame_float = np.clip(frame_float, -1.0, 1.0)
                    # Convert to int16: multiply by 32767 and convert
                    frame_int16 = (frame_float * 32767).astype(np.int16)
                    
                    # Detect wake word
                    try:
                        keyword_index = self.porcupine.process(frame_int16)
                        
                        if keyword_index >= 0:
                            # Add cooldown to prevent multiple rapid detections
                            import time
                            current_time = time.time()
                            if not hasattr(self, '_last_detection_time'):
                                self._last_detection_time = 0
                            
                            # Only trigger if at least 2 seconds since last detection
                            if current_time - self._last_detection_time > 2.0:
                                self._last_detection_time = current_time
                                logger.info("👂 HEARD: 'Hey Misbil'")
                                self.event_bus.publish('wake_word_detected', {
                                    'keyword_index': keyword_index,
                                    'confidence': 1.0  # Porcupine doesn't provide confidence
                                })
                            else:
                                logger.debug("Wake word detected but in cooldown period")
                    except Exception as e:
                        logger.error(f"Error processing wake word: {e}", exc_info=True)
        
        # Store handler and subscribe immediately
        self._process_audio_handler = process_audio
        self.event_bus.subscribe('audio_chunk', process_audio)
        logger.info("✅ Subscribed to 'audio_chunk' events (ready to receive audio)")
        logger.info(f"   Event bus subscribers for 'audio_chunk': {len(self.event_bus.subscribers.get('audio_chunk', []))}")
    
    async def _detection_loop(self):
        """Main detection loop."""
        if not self.porcupine:
            return
        
        frame_length = self.porcupine.frame_length
        sample_rate = self.porcupine.sample_rate
        
        logger.debug(f"Wake word detection active (sample rate: {sample_rate} Hz)")
        
        try:
            while self.running:
                await asyncio.sleep(0.1)
        finally:
            if self._process_audio_handler:
                self.event_bus.unsubscribe('audio_chunk', self._process_audio_handler)
            self.audio_buffer = []  # Clean up
    
    async def shutdown(self):
        """Shutdown wake word detector."""
        await super().shutdown()
        
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        
        if self.porcupine:
            self.porcupine.delete()
            logger.info("Wake word detector shut down")

