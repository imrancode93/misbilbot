# Misbil Bot Project Structure

## Directory Layout

```
misbil-bot/
├── misbil_bot/                 # Main Python package
│   ├── __init__.py            # Package initialization
│   ├── main.py                # Entry point
│   ├── controller.py          # System controller (orchestrator)
│   ├── event_bus.py           # Event-driven communication
│   ├── modules/               # Core modules
│   │   ├── __init__.py
│   │   ├── base.py            # Base module class
│   │   ├── audio_input.py     # Microphone capture
│   │   ├── wake_word.py       # Wake word detection
│   │   ├── speech_to_text.py  # STT (Whisper)
│   │   ├── llm_engine.py      # LLM inference (llama.cpp)
│   │   ├── text_to_speech.py  # TTS (Piper)
│   │   └── ui_display.py      # Touchscreen UI (PyQt5)
│   ├── plugins/              # Optional plugins
│   │   ├── __init__.py
│   │   ├── base.py           # Base plugin class
│   │   ├── timer.py           # Timer/Pomodoro plugin
│   │   └── calendar.py        # Google Calendar plugin
│   └── utils/                 # Utilities
│       ├── __init__.py
│       ├── config.py          # Configuration management
│       └── logger.py          # Logging setup
│
├── config/                    # Configuration files
│   ├── config.example.yaml   # Example configuration
│   └── config.yaml           # Actual config (gitignored)
│
├── credentials.json           # Google Calendar credentials (gitignored)
│
├── models/                    # AI models (gitignored)
│   ├── llm/                  # LLM models (GGUF)
│   ├── stt/                  # STT models (Whisper)
│   ├── tts/                  # TTS models (Piper)
│   └── porcupine/            # Wake word models (Porcupine .ppn files)
│
├── animations/                # GIF animations for UI states (optional)
│   ├── idle.gif              # Idle state animation
│   ├── listening.gif          # Listening state animation
│   ├── thinking.gif           # Thinking state animation
│   └── speaking.gif           # Speaking state animation
│
├── docs/                     # Documentation
│   ├── ARCHITECTURE.md       # System architecture
│   ├── HARDWARE_WIRING.md    # Hardware setup
│   ├── OS_RECOMMENDATION.md  # OS selection guide
│   ├── PERFORMANCE.md        # Optimization guide
│   ├── PROJECT_STRUCTURE.md  # This file
│   └── SETUP.md              # Setup instructions
│
├── scripts/                   # Utility scripts
│   └── test_hardware.py      # Hardware test script
│
├── logs/                      # Log files (gitignored)
│   └── misbil_bot.log
│
├── venv/                      # Python virtual environment (gitignored)
│
├── .gitignore                 # Git ignore rules
├── README.md                  # Project overview
└── requirements.txt           # Python dependencies
```

---

## Module Descriptions

### Core Modules

#### `main.py`
- Entry point for the application
- Initializes `MisbilBot` class
- Handles graceful shutdown
- Sets up signal handlers

#### `controller.py`
- Main system orchestrator
- Manages module lifecycle
- Coordinates event flow
- Handles system-level events

#### `event_bus.py`
- Publish-subscribe event system
- Decouples module communication
- Async event processing
- Thread-safe event handling

### Audio Modules

#### `modules/audio_input.py`
- Continuous microphone capture
- Audio streaming to other modules
- Supports sounddevice and PyAudio
- Circular buffer management

#### `modules/wake_word.py`
- Porcupine-based wake word detection
- Low-power continuous listening
- Custom wake word support
- Emits wake word events

#### `modules/speech_to_text.py`
- Whisper-based transcription
- Supports faster-whisper and OpenAI whisper
- Processes audio after wake word
- Multi-language support

#### `modules/text_to_speech.py`
- Piper TTS for speech synthesis
- Fallback to espeak
- Audio playback
- Multiple voice support

### AI Modules

#### `modules/llm_engine.py`
- llama.cpp integration
- GGUF model loading
- Conversation management
- Streaming responses

### UI Modules

#### `modules/ui_display.py`
- PyQt5/PySide2 touchscreen UI
- Status display with GIF animations
- State-based animations (idle, listening, thinking, speaking)
- Touch event handling
- Theme support

### Utility Modules

#### `utils/config.py`
- YAML configuration loading
- Default configuration
- Configuration validation

#### `utils/logger.py`
- Logging setup
- File and console handlers
- Configurable log levels

---

## Configuration Files

### `config/config.yaml`
Main configuration file (not in git). Contains:
- Audio device settings
- Model paths
- Module parameters
- UI preferences

### `config/config.example.yaml`
Example configuration template with all options documented.

---

## Model Storage

### `models/llm/`
Store GGUF model files here:
- `llama-3.2-3b-instruct-q4_k_m.gguf`
- Other GGUF models

### `models/stt/`
Whisper models are downloaded automatically, but can be stored here.

### `models/tts/`
Piper voice models:
- Voice `.onnx` files
- Voice `.json` config files

### `models/wake_word/`
Porcupine keyword files:
- Custom `.ppn` files

---

## Event Flow

### Typical Interaction

1. **Audio Input** → Continuous audio capture
2. **Wake Word** → Detects "Hey Misbil"
3. **Audio Input** → Records command (5 seconds)
4. **STT** → Transcribes audio to text
5. **LLM** → Generates response
6. **TTS** → Converts response to speech
7. **Audio Output** → Plays speech
8. **UI** → Updates status throughout

### Events

- `audio_chunk` - Audio data chunk
- `wake_word_detected` - Wake word detected
- `start_recording` - Request to start recording
- `audio_recording_complete` - Recording finished
- `transcription_complete` - STT result
- `llm_response_ready` - LLM generated response
- `tts_complete` - TTS finished
- `error` - Error occurred

---

## Adding New Modules

1. Create new file in `misbil_bot/modules/`
2. Inherit from `BaseModule`
3. Implement `initialize()`, `start()`, `shutdown()`
4. Subscribe to events via `event_bus.subscribe()`
5. Publish events via `event_bus.publish()`
6. Register in `controller.py`

Example:
```python
from misbil_bot.modules.base import BaseModule

class MyModule(BaseModule):
    async def initialize(self):
        self.event_bus.subscribe('some_event', self._handle_event)
        self.initialized = True
    
    async def _handle_event(self, event_data):
        # Process event
        self.event_bus.publish('my_response', {'data': 'value'})
```

---

## Testing

### Hardware Test
```bash
python scripts/test_hardware.py
```

Tests:
- Audio input/output
- Display
- Touch input
- I2C bus

### Manual Testing
```bash
# Start bot
python -m misbil_bot.main

# Check logs
tail -f logs/misbil_bot.log
```

---

## Development Workflow

1. **Setup environment**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Configure**:
   ```bash
   cp config/config.example.yaml config/config.yaml
   # Edit config.yaml
   ```

3. **Test hardware**:
   ```bash
   python scripts/test_hardware.py
   ```

4. **Run**:
   ```bash
   python -m misbil_bot.main
   ```

5. **Debug**:
   - Check logs: `logs/misbil_bot.log`
   - Monitor resources: `htop`
   - Check temperature: `vcgencmd measure_temp`

---

## Future Extensions

### Plugins
Create plugins in `misbil_bot/plugins/`:
- Weather plugin
- Timer plugin
- Calendar plugin
- Custom commands

### Cloud Integration
Optional cloud services:
- Cloud LLM fallback
- Model updates
- Backup/sync
- Remote access

### Additional Sensors
- ENS160 air quality
- Light sensor
- Temperature/humidity
- Motion detection

---

## File Size Estimates

| Component | Size |
|-----------|------|
| Codebase | ~100KB |
| OS (Raspberry Pi OS) | ~4GB |
| Whisper model (base) | ~74MB |
| LLM model (3B Q4) | ~2.5GB |
| TTS model (Piper) | ~10MB |
| Total (minimal) | ~6.5GB |
| Total (with 7B LLM) | ~8GB |

---

## Maintenance

### Logs
- Rotate logs regularly
- Monitor log size
- Check for errors

### Models
- Update models periodically
- Test new model versions
- Backup working configurations

### System
- Keep OS updated
- Monitor disk space
- Check system health

---

## Support

For issues:
1. Check logs: `logs/misbil_bot.log`
2. Run hardware test: `python scripts/test_hardware.py`
3. Review configuration: `config/config.yaml`
4. Check documentation: `docs/`

