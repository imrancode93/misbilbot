"""
Text-to-Speech Module - Converts text to speech.
"""

import asyncio
import logging
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    from piper import PiperVoice
    from piper.download import ensure_voice_exists, find_voice
    PIPER_AVAILABLE = True
except ImportError:
    PIPER_AVAILABLE = False
    logger.warning("Piper TTS not available. Install with: pip install piper-tts")

from misbil_bot.modules.base import BaseModule


class TTSModule(BaseModule):
    """Text-to-speech module using Piper."""
    
    def __init__(self, config: dict, event_bus):
        """Initialize TTS module.
        
        Config options:
            voice: Voice name (e.g., 'en_US-lessac-medium')
            model_path: Path to Piper voice model
            output_device: Audio output device (default: None, system default)
            sample_rate: Output sample rate (default: 22050)
        """
        super().__init__(config, event_bus)
        self.voice_name = config.get('voice', 'en_US-lessac-medium')
        self.model_path = config.get('model_path', None)
        self.output_device = config.get('output_device', None)
        self.sample_rate = config.get('sample_rate', 22050)
        
        self.voice = None
        self.processing = False
    
    async def initialize(self):
        """Initialize TTS model."""
        # Always subscribe so we can speak using Piper OR fallback (espeak).
        # Previously, when Piper wasn't installed, we returned early and never spoke.
        self.event_bus.subscribe('llm_response_ready', self._on_llm_response)
        logger.info("✅ TTS module subscribed to 'llm_response_ready' events")

        if not PIPER_AVAILABLE:
            logger.warning("Piper TTS not available. Using system TTS (espeak) fallback.")
            self.voice = None
            self.initialized = True
            return

        try:
            logger.info(f"Loading TTS voice: {self.voice_name}")

            if self.model_path:
                model_path = Path(self.model_path).expanduser()
            else:
                # Try to find or download voice
                try:
                    model_path, config_path = find_voice(self.voice_name)
                except Exception:
                    logger.info(f"Downloading voice: {self.voice_name}")
                    model_path, config_path = ensure_voice_exists(self.voice_name, [])

            self.voice = PiperVoice.load(model_path, config_path=model_path.with_suffix('.json'))

            logger.info("✅ TTS voice loaded (Piper)")
            self.initialized = True

        except Exception as e:
            logger.error(f"Failed to initialize Piper TTS: {e}", exc_info=True)
            logger.info("Falling back to system TTS (espeak)")
            self.voice = None
            self.initialized = True
    
    async def _on_llm_response(self, event_data: dict):
        """Convert LLM response to speech."""
        if self.processing:
            logger.debug("TTS already processing, skipping")
            return
        
        self.processing = True
        text = event_data.get('response', '').strip()
        
        if not text:
            logger.warning("Empty response text, skipping TTS")
            self.processing = False
            return
        
        logger.info(f"🔊 Converting to speech: {text[:50]}...")
        
        try:
            if self.voice:
                # Use Piper TTS
                logger.debug("Using Piper TTS")
                await self._synthesize_piper(text)
            else:
                # Fallback to espeak
                logger.info("Using espeak fallback (Piper not loaded)")
                await self._synthesize_espeak(text)
            
            logger.info("✅ Speech synthesis complete")
            self.event_bus.publish('tts_complete', {
                'text': text
            })
            
        except Exception as e:
            logger.error(f"❌ TTS error: {e}", exc_info=True)
            # Still publish completion so bot can continue
            self.event_bus.publish('tts_complete', {
                'text': text
            })
            self.event_bus.publish('error', {
                'module': 'tts',
                'error': str(e)
            })
        finally:
            self.processing = False
    
    async def _synthesize_piper(self, text: str):
        """Synthesize speech using Piper."""
        # Generate audio
        audio_stream = self.voice.synthesize_stream(text, speaker_id=None)
        
        # Collect audio chunks
        audio_chunks = []
        for audio_bytes in audio_stream:
            audio_chunks.append(audio_bytes)
        
        # Combine and play
        if audio_chunks:
            audio_data = b''.join(audio_chunks)
            await self._play_audio(audio_data, self.sample_rate)
    
    async def _synthesize_espeak(self, text: str):
        """Fallback to espeak system TTS."""
        # Use espeak to synthesize into a temporary WAV file, then play it with paplay
        import tempfile
        import os

        # Create temporary WAV file
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            wav_path = f.name

        try:
            # First: synthesize speech to WAV using espeak
            espeak_cmd = [
                'espeak',
                '-s', '130',      # speed (slower)
                '-a', '200',      # amplitude (louder)
                '-v', 'en',
                text,
                '-w', wav_path,   # output WAV file
            ]

            espeak_process = await asyncio.create_subprocess_exec(
                *espeak_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await espeak_process.wait()

            # Then: play the WAV through PulseAudio sink if configured
            sink_name = self._get_pulse_sink_name()
            if sink_name:
                play_cmd = ['paplay', '--device', sink_name, wav_path]
            else:
                # Fallback to default device
                play_cmd = ['paplay', wav_path]

            play_process = await asyncio.create_subprocess_exec(
                *play_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await play_process.wait()

        finally:
            try:
                if os.path.exists(wav_path):
                    os.unlink(wav_path)
            except Exception:
                pass
    
    def _get_pulse_sink_name(self):
        """Get PulseAudio sink name for the configured output device."""
        if self.output_device is None:
            return None
        
        try:
            # If output_device is a number, try to map it to PulseAudio sink
            if isinstance(self.output_device, int):
                import sounddevice as sd
                devices = sd.query_devices()
                if self.output_device < len(devices):
                    device_name = devices[self.output_device]['name']
                    # For PulseAudio devices, the name might be in format "device_name"
                    # We'll use paplay which accepts device names
                    return device_name
            # If it's a string, use it directly (could be PulseAudio sink name or ALSA device)
            elif isinstance(self.output_device, str):
                return self.output_device
        except Exception as e:
            logger.warning(f"Could not resolve PulseAudio sink: {e}")
        
        return None
    
    async def _play_audio(self, audio_data: bytes, sample_rate: int):
        """Play audio data."""
        # Save to temporary WAV file and play
        import tempfile
        import wave
        
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            temp_path = f.name
            
            # Write WAV file
            with wave.open(temp_path, 'wb') as wav_file:
                wav_file.setnchannels(1)  # Mono
                wav_file.setsampwidth(2)  # 16-bit
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_data)
            
            # Try PulseAudio first (better for Bluetooth)
            sink_name = self._get_pulse_sink_name()
            if sink_name:
                try:
                    # Use paplay for PulseAudio (works with Bluetooth)
                    process = await asyncio.create_subprocess_exec(
                        'paplay',
                        '--device', sink_name,
                        temp_path,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE
                    )
                    await process.wait()
                    Path(temp_path).unlink()
                    return
                except Exception as e:
                    logger.warning(f"paplay failed, falling back to aplay: {e}")
            
            # Fallback to aplay with device specification
            cmd = ['aplay']
            if self.output_device is not None:
                if isinstance(self.output_device, int):
                    # Get ALSA device name
                    try:
                        import sounddevice as sd
                        devices = sd.query_devices()
                        if self.output_device < len(devices):
                            device_name = devices[self.output_device]['name']
                            # Try to find matching ALSA device
                            cmd.extend(['-D', f'plughw:{self.output_device},0'])
                    except:
                        pass
                elif isinstance(self.output_device, str):
                    cmd.extend(['-D', self.output_device])
            
            cmd.append(temp_path)
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            await process.wait()
            
            # Cleanup
            Path(temp_path).unlink()
    
    async def shutdown(self):
        """Shutdown TTS module."""
        await super().shutdown()
        self.voice = None

