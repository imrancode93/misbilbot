# Misbil Bot References & Resources

## Project Inspiration

### Pomodoro Bot (Viam)
- **Concept**: Desktop AI assistant with physical embodiment
- **Reference**: https://www.viam.com/resources/pomodoro-bot
- **Note**: Misbil Bot is built from scratch, not using Viam SDK
- **Inspiration**: Physical AI assistant concept, desktop form factor
- **Reference Code**: See `docs/VIAM_REFERENCE_ANALYSIS.md` for detailed comparison

### Mycroft Mark 1
- **Open-source voice assistant** with physical device
- **Reference**: https://mycroft.ai/
- **Inspiration**: Open-source approach, community-driven
- **GitHub**: https://github.com/MycroftAI

---

## Hardware References

### Raspberry Pi Projects
- **Official Documentation**: https://www.raspberrypi.com/documentation/
- **Raspberry Pi Forums**: https://forums.raspberrypi.com/
- **MagPi Magazine**: https://magpi.raspberrypi.com/

### Audio Processing
- **ALSA Documentation**: https://www.alsa-project.org/
- **PyAudio**: https://people.csail.mit.edu/hubert/pyaudio/
- **sounddevice**: https://python-sounddevice.readthedocs.io/

### Display & Touch
- **PyQt5 Documentation**: https://www.riverbankcomputing.com/static/Docs/PyQt5/
- **Raspberry Pi Touchscreen Setup**: https://www.raspberrypi.com/documentation/computers/configuration.html#touchscreen

---

## AI/ML References

### Wake Word Detection
- **Porcupine (Picovoice)**: https://picovoice.ai/docs/porcupine/
- **GitHub**: https://github.com/Picovoice/porcupine
- **License**: Apache 2.0
- **Custom Wake Words**: https://picovoice.ai/docs/porcupine/quick-start/

### Speech-to-Text
- **Whisper (OpenAI)**: https://github.com/openai/whisper
- **faster-whisper**: https://github.com/guillaumekln/faster-whisper
- **Whisper.cpp**: https://github.com/ggerganov/whisper.cpp
- **Paper**: https://arxiv.org/abs/2212.04356

### Large Language Models
- **llama.cpp**: https://github.com/ggerganov/llama.cpp
- **GGUF Format**: https://github.com/ggerganov/ggml/blob/master/docs/gguf.md
- **Model Hub**: https://huggingface.co/models?search=gguf
- **TheBloke Models**: https://huggingface.co/TheBloke (quantized models)

### Text-to-Speech
- **Piper TTS**: https://github.com/rhasspy/piper
- **Coqui TTS**: https://github.com/coqui-ai/TTS
- **espeak-ng**: http://espeak.sourceforge.net/

---

## Software Architecture References

### Event-Driven Architecture
- **Event Sourcing**: https://martinfowler.com/eaaDev/EventSourcing.html
- **Pub/Sub Pattern**: https://en.wikipedia.org/wiki/Publish%E2%80%93subscribe_pattern
- **Python asyncio**: https://docs.python.org/3/library/asyncio.html

### Modular Design
- **Plugin Architecture**: https://martinfowler.com/articles/pluginArchitecture.html
- **Python Plugin System**: https://pluggy.readthedocs.io/

---

## Similar Open-Source Projects

### Voice Assistants
1. **Rhasspy**
   - Offline voice assistant
   - Reference: https://rhasspy.readthedocs.io/
   - GitHub: https://github.com/rhasspy/rhasspy

2. **Jasper (discontinued)**
   - Open-source voice assistant
   - Reference: https://jasperproject.github.io/

3. **OpenVoice**
   - Voice cloning and TTS
   - Reference: https://github.com/myshell-ai/OpenVoice

### Home Automation
1. **Home Assistant**
   - Open-source home automation
   - Reference: https://www.home-assistant.io/
   - Inspiration: Local-first approach

2. **OpenHAB**
   - Home automation platform
   - Reference: https://www.openhab.org/

### AI Assistants
1. **LangChain**
   - LLM application framework
   - Reference: https://www.langchain.com/

2. **Ollama**
   - Local LLM runner
   - Reference: https://ollama.ai/
   - GitHub: https://github.com/ollama/ollama

---

## Hardware Component References

### Raspberry Pi 4
- **Official Site**: https://www.raspberrypi.com/products/raspberry-pi-4-model-b/
- **Specifications**: 4GB/8GB RAM, USB-C power, dual HDMI
- **GPIO Pinout**: https://pinout.xyz/

### Audio Amplifiers
- **PAM8403**: Class-D amplifier module
- **Datasheet**: Search "PAM8403 datasheet"
- **Alternative**: MAX98357A I2S amplifier

### Displays
- **Raspberry Pi Touchscreen**: https://www.raspberrypi.com/products/raspberry-pi-touch-display/
- **HDMI Displays**: Various 4-7 inch options
- **Calibration**: xinput_calibrator

### Sensors
- **ENS160**: Air quality sensor (I2C)
- **Datasheet**: Search "ENS160 datasheet"
- **Adafruit Guide**: https://learn.adafruit.com/

---

## Operating System References

### Raspberry Pi OS
- **Official Site**: https://www.raspberrypi.com/software/
- **Documentation**: https://www.raspberrypi.com/documentation/computers/getting-started.html
- **64-bit Version**: Recommended for AI workloads

### Alternative OS Options
- **Ubuntu Server for Pi**: https://ubuntu.com/download/raspberry-pi
- **Arch Linux ARM**: https://archlinuxarm.org/
- **Comparison**: See `docs/OS_RECOMMENDATION.md`

---

## Model Resources

### GGUF Models
- **HuggingFace GGUF Models**: https://huggingface.co/models?search=gguf
- **TheBloke**: https://huggingface.co/TheBloke (quantized models)
- **Recommended Models**:
  - Llama 3.2 3B: https://huggingface.co/TheBloke/Llama-3.2-3B-Instruct-GGUF
  - Phi-3 Mini: https://huggingface.co/TheBloke/Phi-3-mini-4k-instruct-GGUF
  - Mistral 7B: https://huggingface.co/TheBloke/Mistral-7B-Instruct-v0.2-GGUF

### Whisper Models
- **Model Sizes**: tiny, base, small, medium, large
- **Download**: Automatic via faster-whisper
- **Languages**: Multi-language support

### TTS Voices
- **Piper Voices**: https://github.com/rhasspy/piper/releases
- **Coqui Voices**: https://github.com/coqui-ai/TTS/wiki/Released-Models

---

## Development Tools

### Python
- **Python 3.11+**: https://www.python.org/
- **Virtual Environments**: https://docs.python.org/3/tutorial/venv.html
- **pip**: https://pip.pypa.io/

### Version Control
- **Git**: https://git-scm.com/
- **GitHub**: https://github.com/

### IDEs
- **VS Code**: https://code.visualstudio.com/
- **PyCharm**: https://www.jetbrains.com/pycharm/

---

## Documentation Standards

### Markdown
- **Markdown Guide**: https://www.markdownguide.org/
- **GitHub Flavored Markdown**: https://github.github.com/gfm/

### API Documentation
- **Sphinx**: https://www.sphinx-doc.org/
- **MkDocs**: https://www.mkdocs.org/

---

## Community Resources

### Forums
- **Raspberry Pi Forums**: https://forums.raspberrypi.com/
- **Reddit r/raspberry_pi**: https://www.reddit.com/r/raspberry_pi/
- **Stack Overflow**: https://stackoverflow.com/questions/tagged/raspberry-pi

### Discord/Slack
- **Raspberry Pi Discord**: Official community
- **Home Assistant Discord**: For automation ideas

---

## Academic References

### Papers
1. **Whisper**: "Robust Speech Recognition via Large-Scale Weak Supervision"
   - https://arxiv.org/abs/2212.04356

2. **LLaMA**: "LLaMA: Open and Efficient Foundation Language Models"
   - https://arxiv.org/abs/2302.13971

3. **Porcupine**: Picovoice documentation and research

---

## Legal & Licensing

### Open Source Licenses
- **MIT License**: Permissive, used by many components
- **Apache 2.0**: Porcupine, some ML models
- **GPL/LGPL**: PyQt5 (GPL), PySide2 (LGPL)

### Model Licenses
- **Llama Models**: Meta AI license (check specific model)
- **Whisper**: MIT License
- **Piper**: MIT License

---

## Performance Benchmarks

### Raspberry Pi 4 Benchmarks
- **CPU**: ARM Cortex-A72, 1.5-1.8 GHz
- **RAM**: 2GB/4GB/8GB options
- **AI Inference**: See `docs/PERFORMANCE.md`

### Model Performance
- **Whisper tiny**: ~100ms per second of audio
- **LLM 3B Q4**: ~10-20 tokens/second
- **LLM 7B Q4**: ~5-10 tokens/second

---

## Design Inspiration

### Product Design
- **Dieter Rams**: Braun design principles
- **Apple**: Minimalist, functional design
- **Google**: Friendly tech aesthetic

### UI/UX
- **Material Design**: https://material.io/
- **Human Interface Guidelines**: https://developer.apple.com/design/

---

## Additional Resources

### Tutorials
- **Raspberry Pi Tutorials**: https://www.raspberrypi.com/learning/
- **Python Async**: https://realpython.com/async-io-python/
- **Audio Processing**: https://realpython.com/python-audio-processing/

### Books
- "Raspberry Pi Cookbook" by Simon Monk
- "Python for Everybody" by Charles Severance
- "Designing with Sound" by Amber Case

---

## Contributing Resources

### Code Style
- **PEP 8**: https://pep8.org/
- **Black**: https://black.readthedocs.io/ (code formatter)
- **Flake8**: https://flake8.pycqa.org/ (linter)

### Testing
- **pytest**: https://docs.pytest.org/
- **unittest**: https://docs.python.org/3/library/unittest.html

---

**Note**: This reference list is maintained to help developers understand the ecosystem and find relevant resources. Links may change over time.

