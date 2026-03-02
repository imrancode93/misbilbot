"""
Audio Input Module - Captures audio from microphone.
"""

import asyncio
import logging
import numpy as np
from typing import Optional

try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
except ImportError:
    try:
        import pyaudio
        SOUNDDEVICE_AVAILABLE = False
    except ImportError:
        raise ImportError("Neither sounddevice nor pyaudio is installed")

from misbil_bot.modules.base import BaseModule

logger = logging.getLogger(__name__)


class AudioInputModule(BaseModule):
    """Audio input module for microphone capture."""
    
    def __init__(self, config: dict, event_bus):
        """Initialize audio input module.
        
        Config options:
            sample_rate: Audio sample rate (default: 16000)
            channels: Number of channels (default: 1)
            chunk_size: Audio chunk size in samples (default: 1024)
            device: Audio device index (default: None, auto-detect)
        """
        super().__init__(config, event_bus)
        self.sample_rate = config.get('sample_rate', 16000)
        self.channels = config.get('channels', 1)
        self.chunk_size = config.get('chunk_size', 1024)
        self.device = config.get('device', None)
        
        self.stream = None
        self.audio_buffer = []
        self.recording = False
        self._task = None
    
    async def initialize(self):
        """Initialize audio input."""
        if SOUNDDEVICE_AVAILABLE:
            # List available devices
            devices = sd.query_devices()
            logger.info(f"Available audio devices: {len(devices)}")
            
            if self.device is not None:
                # Validate device exists and has input channels
                try:
                    device_info = sd.query_devices(self.device)
                    device_name = device_info['name']
                    device_input_channels = device_info['max_input_channels']
                    device_samplerate = device_info.get('default_samplerate', 44100)
                    
                    logger.info(f"Using audio input device: {self.device} - '{device_name}'")
                    logger.info(f"  Input channels: {device_input_channels}")
                    logger.info(f"  Default sample rate: {device_samplerate} Hz")
                    
                    # Check if device has input capability
                    if device_input_channels == 0:
                        logger.error(f"❌ Device {self.device} ('{device_name}') has NO input channels!")
                        logger.error("   This device cannot be used for microphone input.")
                        logger.error("   Please check your config.yaml and select a device with input channels.")
                        raise ValueError(f"Device {self.device} has no input channels")
                    
                    # If configured rate doesn't match device default, use device default
                    if device_samplerate != self.sample_rate:
                        logger.warning(f"Device {self.device} default sample rate is {device_samplerate} Hz, but config specifies {self.sample_rate} Hz")
                        logger.info(f"Using device default sample rate: {device_samplerate} Hz")
                        self.sample_rate = int(device_samplerate)
                    
                    logger.info(f"✅ Audio input device validated successfully")
                    
                except IndexError:
                    logger.error(f"❌ Device index {self.device} not found!")
                    logger.error("   Available devices:")
                    for i, d in enumerate(devices):
                        if d['max_input_channels'] > 0:
                            logger.error(f"     [{i}] {d['name']} ({d['max_input_channels']} input channels)")
                    raise ValueError(f"Audio device {self.device} not found")
                except Exception as e:
                    logger.error(f"❌ Error validating audio device {self.device}: {e}")
                    raise
            else:
                # Auto-detect default input device
                default_input = sd.query_devices(kind='input')
                logger.info(f"No device specified, using default input: {default_input['name']}")
                self.device = default_input['index']
        else:
            # PyAudio initialization
            self.pyaudio = pyaudio.PyAudio()
            device_count = self.pyaudio.get_device_count()
            logger.info(f"Available audio devices: {device_count}")
        
        # Subscribe to start_recording events
        self.event_bus.subscribe('start_recording', self._on_start_recording)
        
        self.initialized = True
        logger.info(f"Audio input module initialized (sample rate: {self.sample_rate} Hz)")
    
    async def _on_start_recording(self, event_data: dict):
        """Handle start_recording event."""
        duration = event_data.get('duration', 5.0)
        logger.info("🔴 RECORDING... (speak now)")
        # Play beep to indicate recording started
        await self._play_beep()
        # Start recording in background
        asyncio.create_task(self.start_recording(duration))
    
    async def _play_beep(self):
        """Play a beep sound to indicate recording started."""
        try:
            if SOUNDDEVICE_AVAILABLE:
                # Generate a short beep (440 Hz for 0.2 seconds)
                beep_duration = 0.2
                beep_freq = 440
                t = np.linspace(0, beep_duration, int(self.sample_rate * beep_duration))
                beep = np.sin(2 * np.pi * beep_freq * t).astype(np.float32)
                # Play beep
                sd.play(beep, samplerate=self.sample_rate)
                sd.wait()
        except Exception as e:
            logger.warning(f"Could not play beep: {e}")
    
    async def start(self):
        """Start continuous audio capture."""
        # Set running flag (don't call super().start() as it has an infinite loop)
        self.running = True
        logger.debug(f"{self.__class__.__name__} started")
        try:
            await self._capture_loop()
        except Exception as e:
            logger.error(f"❌ Error in capture loop: {e}", exc_info=True)
            raise
    
    async def _capture_loop(self):
        """Main audio capture loop."""
        if SOUNDDEVICE_AVAILABLE:
            await self._capture_sounddevice()
        else:
            await self._capture_pyaudio()
    
    async def _capture_sounddevice(self):
        """Capture using sounddevice."""
        audio_chunk_count = [0]  # Use list to allow modification in nested function
        
        def audio_callback(indata, frames, time, status):
            if status:
                logger.warning(f"Audio callback status: {status}")
            
            audio_chunk_count[0] += 1
            # Log first chunk only (quiet after that)
            if audio_chunk_count[0] == 1:
                logger.info("🎤 Microphone active - listening for wake word...")
            
            # Convert to numpy array
            audio_data = indata[:, 0] if self.channels > 1 else indata.flatten()
            
            # Publish audio chunk
            try:
                self.event_bus.publish('audio_chunk', {
                    'audio': audio_data.tobytes(),
                    'sample_rate': self.sample_rate
                })
            except Exception as e:
                logger.error(f"Failed to publish audio chunk: {e}")
        
        try:
            logger.debug("Starting audio capture...")
            stream = sd.InputStream(
                device=self.device,
                channels=self.channels,
                samplerate=self.sample_rate,
                blocksize=self.chunk_size,
                callback=audio_callback,
                dtype=np.float32
            )
            stream.start()
            logger.debug("Audio input stream started")
            
            # Keep running until shutdown
            try:
                while self.running:
                    await asyncio.sleep(0.1)
            finally:
                logger.info("Stopping audio stream...")
                stream.stop()
                stream.close()
                logger.info("Audio capture stopped")
                
        except Exception as e:
            logger.error(f"❌ Audio capture error: {e}", exc_info=True)
            self.event_bus.publish('error', {
                'module': 'audio_input',
                'error': str(e)
            })
    
    async def _capture_pyaudio(self):
        """Capture using PyAudio."""
        stream = self.pyaudio.open(
            format=pyaudio.paFloat32,
            channels=self.channels,
            rate=self.sample_rate,
            input=True,
            frames_per_buffer=self.chunk_size,
            input_device_index=self.device
        )
        
        try:
            logger.info("Audio capture started")
            while self.running:
                data = stream.read(self.chunk_size, exception_on_overflow=False)
                audio_array = np.frombuffer(data, dtype=np.float32)
                
                self.event_bus.publish('audio_chunk', {
                    'audio': audio_array.tobytes(),
                    'sample_rate': self.sample_rate
                })
                
                await asyncio.sleep(0.01)  # Small delay
        except Exception as e:
            logger.error(f"Audio capture error: {e}", exc_info=True)
            self.event_bus.publish('error', {
                'module': 'audio_input',
                'error': str(e)
            })
        finally:
            stream.stop_stream()
            stream.close()
    
    async def start_recording(self, duration: float = 5.0):
        """Start recording for specified duration.
        
        Args:
            duration: Recording duration in seconds
        """
        self.recording = True
        self.audio_buffer = []
        
        # Subscribe to audio chunks temporarily
        def collect_audio(event_data):
            self.audio_buffer.append(event_data['audio'])
        
        self.event_bus.subscribe('audio_chunk', collect_audio)
        
        await asyncio.sleep(duration)
        
        self.recording = False
        self.event_bus.unsubscribe('audio_chunk', collect_audio)
        
        # Combine all chunks
        if self.audio_buffer:
            combined_audio = b''.join(self.audio_buffer)
            self.event_bus.publish('audio_recording_complete', {
                'audio': combined_audio,
                'sample_rate': self.sample_rate,
                'duration': duration
            })
            logger.debug(f"Recording complete: {duration}s")
    
    async def shutdown(self):
        """Shutdown audio input."""
        await super().shutdown()
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        
        if not SOUNDDEVICE_AVAILABLE and hasattr(self, 'pyaudio'):
            self.pyaudio.terminate()

