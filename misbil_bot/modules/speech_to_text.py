"""
Speech-to-Text Module - Converts speech to text using Whisper.
"""

import asyncio
import logging
import numpy as np
from pathlib import Path

import logging

logger = logging.getLogger(__name__)

try:
    from scipy import signal
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False
    logger.warning("scipy not available. Audio resampling may not work properly.")

try:
    from faster_whisper import WhisperModel
    WHISPER_AVAILABLE = True
    WHISPER_TYPE = 'faster'
except ImportError:
    try:
        import whisper
        WHISPER_AVAILABLE = True
        WHISPER_TYPE = 'openai'
    except ImportError:
        WHISPER_AVAILABLE = False
        WHISPER_TYPE = None
        logger.warning("Whisper not available. Install with: pip install faster-whisper")

from misbil_bot.modules.base import BaseModule


class STTModule(BaseModule):
    """Speech-to-text module using Whisper."""
    
    def __init__(self, config: dict, event_bus):
        """Initialize STT module.
        
        Config options:
            model_size: Whisper model size (tiny, base, small, medium, large)
            device: Device to use (cpu, cuda) - default: cpu
            language: Language code (e.g., 'en') - default: None (auto-detect)
            model_path: Path to local model (optional)
        """
        super().__init__(config, event_bus)
        self.model_size = config.get('model_size', 'base')
        self.device = config.get('device', 'cpu')
        self.language = config.get('language', None)
        self.model_path = config.get('model_path', None)
        
        self.model = None
        self.processing = False
    
    async def initialize(self):
        """Initialize Whisper model (lazy loading)."""
        if not WHISPER_AVAILABLE:
            logger.error("Whisper not available. STT will not work.")
            self.initialized = True
            return
        
        try:
            logger.info(f"Loading Whisper model: {self.model_size} (this may download from HuggingFace on first use)")
            
            # Load model in thread to avoid blocking
            if WHISPER_TYPE == 'faster':
                # Use faster-whisper - load in thread to avoid blocking
                import asyncio
                self.model = await asyncio.to_thread(
                    lambda: WhisperModel(
                        self.model_size,
                        device=self.device,
                        compute_type="int8" if self.device == "cpu" else "float16"
                    )
                )
            elif WHISPER_TYPE == 'openai':
                # Use OpenAI whisper
                import asyncio
                self.model = await asyncio.to_thread(
                    lambda: whisper.load_model(self.model_size)
                )
            else:
                raise ImportError("No Whisper implementation available")
            
            logger.info("✅ Whisper model loaded and ready")
            self.initialized = True
            
            # Subscribe to wake word and audio recording events
            self.event_bus.subscribe('wake_word_detected', self._on_wake_word)
            self.event_bus.subscribe('audio_recording_complete', self._on_audio_ready)
            
        except Exception as e:
            logger.error(f"Failed to initialize STT: {e}", exc_info=True)
            self.initialized = True  # Mark as initialized to prevent blocking
            raise
    
    async def _on_wake_word(self, event_data: dict):
        """Handle wake word detection - trigger recording."""
        if self.processing:
            logger.debug("Already processing, ignoring wake word")
            return
        
        # Request audio recording from audio_input module (longer duration for better capture)
        self.event_bus.publish('start_recording', {'duration': 8.0})
    
    async def _on_audio_ready(self, event_data: dict):
        """Process audio recording."""
        if self.processing or not self.model:
            return
        
        self.processing = True
        logger.info("🔄 Listening to your question...")
        
        try:
            audio_bytes = event_data.get('audio')
            sample_rate = event_data.get('sample_rate', 16000)
            
            # Convert bytes to numpy array
            audio_array = np.frombuffer(audio_bytes, dtype=np.float32)
            
            # Normalize if needed
            if audio_array.max() > 1.0:
                audio_array = audio_array / 32768.0
            
            # Resample to 16kHz if needed (Whisper expects 16kHz)
            target_sample_rate = 16000
            if sample_rate != target_sample_rate:
                logger.debug(f"Resampling audio from {sample_rate} Hz to {target_sample_rate} Hz")
                if SCIPY_AVAILABLE:
                    num_samples = int(len(audio_array) * target_sample_rate / sample_rate)
                    audio_array = signal.resample(audio_array, num_samples)
                else:
                    # Simple decimation (not ideal but works)
                    decimation_factor = int(sample_rate / target_sample_rate)
                    audio_array = audio_array[::decimation_factor]
                sample_rate = target_sample_rate
            
            # Transcribe
            if hasattr(self.model, 'transcribe'):
                # faster-whisper - audio must already be at correct sample rate
                # The model expects audio at 16kHz, which we've already resampled to
                segments, info = self.model.transcribe(
                    audio_array,
                    language=self.language,
                    beam_size=5
                    # Note: faster-whisper doesn't take sample_rate parameter
                    # Audio must be resampled to 16kHz before calling transcribe()
                )
                
                # Collect segments
                text_parts = []
                for segment in segments:
                    text_parts.append(segment.text)
                
                text = ' '.join(text_parts).strip()
            else:
                # OpenAI whisper
                result = self.model.transcribe(
                    audio_array,
                    language=self.language
                )
                text = result['text'].strip()
            
            if text:
                # Make the user's question very visible
                logger.info("")
                logger.info("=" * 60)
                logger.info(f"❓ YOUR QUESTION: {text}")
                logger.info("=" * 60)
                logger.info("")
            else:
                # Empty transcription - will be handled by controller
                logger.info("⚠️ No speech detected after wake word")
                text = ""  # Empty transcription
            
            self.event_bus.publish('transcription_complete', {
                'text': text,
                'language': self.language or 'auto',
                'confidence': 1.0  # Whisper doesn't provide confidence scores
            })
            
        except Exception as e:
            logger.error(f"STT processing error: {e}", exc_info=True)
            self.event_bus.publish('error', {
                'module': 'stt',
                'error': str(e)
            })
        finally:
            self.processing = False
    
    async def shutdown(self):
        """Shutdown STT module."""
        await super().shutdown()
        self.model = None

