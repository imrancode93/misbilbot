# Misbil Bot - Custom AI Desktop Assistant

A fully offline-capable AI assistant for Raspberry Pi 4, built from scratch with Python.

**No Viam. No cloud dependencies. Fully open-source and offline-first.**

---

## 🎯 Overview

Misbil Bot is a custom AI desktop assistant inspired by the Pomodoro Bot concept, but implemented entirely from scratch with a modular, event-driven architecture. It runs completely offline on Raspberry Pi 4 hardware.

### Key Features
- ✅ **Offline wake word detection** (Porcupine)
- ✅ **Offline speech-to-text** (Whisper)
- ✅ **Local LLM inference** (llama.cpp + GGUF models)
- ✅ **Text-to-speech** (Piper TTS)
- ✅ **Touchscreen UI** (PyQt5)
- ✅ **Event-driven architecture**
- ✅ **Plugin system** for extensibility
- ✅ **No cloud dependencies** (optional cloud integration available)

---

## 📋 Hardware Requirements

### Required
- **Raspberry Pi 4** (4GB+ RAM recommended)
- **4-inch HDMI Capacitive Touch Display** (720×720)
- **USB Microphone**
- **Speaker** (4-8Ω, 3-5W)
- **PAM8403 Amplifier Module**
- **Power Supply** (5V 3A USB-C)
- **microSD Card** (32GB+ Class 10) or **SSD** (via USB 3.0)

### Optional
- ENS160 Air Quality Sensor (I2C)
- Light Sensor
- Cooling Fan

---

## 🚀 Quick Start

### 1. Install OS
- Download and flash **Raspberry Pi OS 64-bit** (see [OS_RECOMMENDATION.md](docs/OS_RECOMMENDATION.md))
- Enable SSH and configure WiFi

### 2. Setup Hardware
- Wire all components (see [HARDWARE_WIRING.md](docs/HARDWARE_WIRING.md))
- Test hardware: `python scripts/test_hardware.py`

### 3. Install Software
```bash
# Install dependencies
sudo apt install -y python3-pip python3-venv python3-dev build-essential \
    cmake git alsa-utils pulseaudio libasound2-dev portaudio19-dev \
    python3-pyqt5 libsndfile1-dev ffmpeg sox

# Clone/copy project
cd ~
mkdir misbil-bot && cd misbil-bot
# Copy project files here

# Setup virtual environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 4. Configure
```bash
cp config/config.example.yaml config/config.yaml
nano config/config.yaml  # Edit configuration
```

### 5. Download Models
- **LLM**: Download GGUF model (3B recommended for Pi 4)
- **STT**: Whisper models download automatically
- **TTS**: Piper voices download automatically

### 6. Run
```bash
python -m misbil_bot.main
```

**For detailed instructions, see [QUICKSTART.md](docs/QUICKSTART.md)**

---

## 📚 Documentation

- **[QUICKSTART.md](docs/QUICKSTART.md)** - Get started in 30 minutes
- **[OS_RECOMMENDATION.md](docs/OS_RECOMMENDATION.md)** - OS selection and justification
- **[ARCHITECTURE.md](docs/ARCHITECTURE.md)** - System architecture and design
- **[HARDWARE_WIRING.md](docs/HARDWARE_WIRING.md)** - Hardware setup guide
- **[SETUP.md](docs/SETUP.md)** - Complete setup instructions
- **[PERFORMANCE.md](docs/PERFORMANCE.md)** - Optimization guide
- **[PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md)** - Code organization
- **[DESIGN.md](docs/DESIGN.md)** - Physical design concept and specifications
- **[REFERENCES.md](docs/REFERENCES.md)** - Project references and resources

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────┐
│         System Controller                │
│         (Event Bus)                      │
└─────┬───────────────────────────────────┘
      │
      ├── Audio Input → Wake Word → STT
      │                              │
      │                              ▼
      └── UI Display ← TTS ← LLM Engine
```

**Event-driven, modular design** - All components communicate via events, making it easy to extend and modify.

See [ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed architecture.

---

## 🧩 Project Structure

```
misbil-bot/
├── misbil_bot/          # Main Python package
│   ├── modules/         # Core modules (audio, wake_word, stt, llm, tts, ui)
│   ├── plugins/        # Plugin system
│   └── utils/          # Utilities (config, logger)
├── config/             # Configuration files
├── models/             # AI models (gitignored)
├── docs/               # Documentation
├── scripts/            # Utility scripts
└── logs/               # Log files (gitignored)
```

---

## 🔧 Configuration

Edit `config/config.yaml` to customize:
- Audio device settings
- Model paths and sizes
- Wake word sensitivity
- LLM parameters (temperature, context window)
- UI theme and display settings

See `config/config.example.yaml` for all options.

---

## 🎨 Features

### Physical Design
- **Minimalist aesthetic**: Rounded cube design with matte white finish
- **Friendly face**: Expressive display with eyes, nose, and smile
- **Purple accents**: Vibrant purple borders and interactive elements
- **Modular construction**: Hinged sections for easy access and maintenance
- **Desktop form factor**: Compact, approachable design

See [DESIGN.md](docs/DESIGN.md) for complete design specifications.

### Wake Word Detection
- Porcupine-based offline detection
- Custom wake word support
- Low-power continuous listening

### Speech-to-Text
- Whisper-based transcription
- Multiple model sizes (tiny/base/small)
- Multi-language support

### LLM Engine
- llama.cpp integration
- GGUF model support
- Conversation history
- Configurable parameters

### Text-to-Speech
- Piper TTS (offline)
- Multiple voices
- Natural-sounding speech

### Touchscreen UI
- PyQt5-based interface
- Status indicators
- Touch interactions
- Dark/light themes
- Face expression states (idle, listening, thinking, speaking)

---

## ⚡ Performance

On Raspberry Pi 4 with 3B LLM model:
- **Wake word**: <200ms
- **STT**: 2-5 seconds
- **LLM response**: 5-10 seconds
- **TTS**: 1-2 seconds
- **Total**: 10-20 seconds end-to-end

See [PERFORMANCE.md](docs/PERFORMANCE.md) for optimization tips.

---

## 🔌 Plugins

Extend functionality with plugins:
- Subscribe to events
- Register custom commands
- Add UI elements
- Extend LLM context

See `misbil_bot/plugins/` for examples.

---

## 🛠️ Development

### Setup Development Environment
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Run Tests
```bash
python scripts/test_hardware.py
```

### Debug
```bash
# Check logs
tail -f logs/misbil_bot.log

# Monitor resources
htop
vcgencmd measure_temp
```

---

## 📦 Dependencies

All dependencies are open-source:
- **Audio**: sounddevice, numpy
- **Wake Word**: pvporcupine
- **STT**: faster-whisper
- **LLM**: llama-cpp-python
- **TTS**: piper-tts
- **UI**: PyQt5
- **Config**: PyYAML

See `requirements.txt` for complete list.

---

## 🚫 What This Project Is NOT

- ❌ **Not using Viam** - Built from scratch
- ❌ **Not cloud-dependent** - Fully offline
- ❌ **Not proprietary** - All open-source
- ❌ **Not locked-in** - No vendor dependencies

---

## 🔮 Future Enhancements

- [ ] Plugin marketplace
- [ ] Cloud integration (optional)
- [ ] Additional sensors
- [ ] Voice cloning
- [ ] Multi-language support
- [ ] Mobile app companion

---

## 📝 License

MIT License - See LICENSE file (if added)

---

## 🤝 Contributing

This is a custom project, but contributions are welcome:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

---

## 📞 Support

For issues:
1. Check logs: `logs/misbil_bot.log`
2. Run hardware test: `python scripts/test_hardware.py`
3. Review documentation: `docs/`
4. Check configuration: `config/config.yaml`

---

## 🙏 Acknowledgments

- Inspired by Pomodoro Bot concept
- Built with open-source tools
- Designed for Raspberry Pi community

---

**Built with ❤️ for offline AI assistants**

