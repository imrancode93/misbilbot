# Misbil Bot Quick Start Guide

Get Misbil Bot running in 30 minutes!

---

## Prerequisites Checklist

- [ ] Raspberry Pi 4 (4GB+ RAM)
- [ ] microSD card (32GB+) or SSD
- [ ] All hardware connected (see `HARDWARE_WIRING.md`)
- [ ] Raspberry Pi OS 64-bit installed
- [ ] SSH access or keyboard/monitor

---

## Step 1: Initial Setup (5 minutes)

### 1.1 Update System
```bash
sudo apt update
sudo apt upgrade -y
sudo reboot
```

### 1.2 Enable Interfaces
```bash
sudo raspi-config
```
Enable:
- **Interface Options → I2C → Enable**
- **Interface Options → SPI → Enable** (if using analog sensors)

### 1.3 Install Base Packages
```bash
sudo apt install -y \
    python3-pip \
    python3-venv \
    python3-dev \
    build-essential \
    cmake \
    git \
    alsa-utils \
    pulseaudio \
    libasound2-dev \
    portaudio19-dev \
    python3-pyqt5 \
    libsndfile1-dev \
    ffmpeg \
    sox
```

---

## Step 2: Install Misbil Bot (5 minutes)

### 2.1 Clone/Copy Project
```bash
cd ~
mkdir misbil-bot
cd misbil-bot
# Copy all project files here
```

### 2.2 Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip setuptools wheel
```

### 2.3 Install Dependencies
```bash
pip install -r requirements.txt
```

**Note**: Some packages may take 10-15 minutes to compile on Pi 4.

---

## Step 3: Configure (5 minutes)

### 3.1 Create Config File
```bash
cp config/config.example.yaml config/config.yaml
nano config/config.yaml
```

### 3.2 Find Audio Devices
```bash
# List audio devices
python -c "import sounddevice as sd; print(sd.query_devices())"
```

Update `config/config.yaml` with your device indices.

### 3.3 Test Hardware
```bash
python scripts/test_hardware.py
```

Fix any issues before proceeding.

---

## Step 4: Download Models (10-15 minutes)

### 4.1 Wake Word (Porcupine)
```bash
# Porcupine models are included or download from Picovoice
# For custom wake word, you'll need to train one
```

### 4.2 Speech-to-Text (Whisper)
```bash
# Models download automatically on first use
# For Pi 4, recommend 'tiny' or 'base'
# Edit config.yaml: stt.model_size: 'base'
```

### 4.3 LLM Model (GGUF)
```bash
mkdir -p models/llm

# Download a 3B model (recommended for Pi 4)
pip install huggingface-hub
huggingface-cli download TheBloke/Llama-3.2-3B-Instruct-GGUF \
    llama-3.2-3b-instruct-q4_k_m.gguf \
    --local-dir models/llm

# Update config.yaml:
# llm.model_path: models/llm/llama-3.2-3b-instruct-q4_k_m.gguf
```

**Model sizes:**
- 3B model: ~2.5GB (recommended)
- 7B model: ~4.5GB (slower but better quality)

### 4.4 Text-to-Speech (Piper)
```bash
# Piper voices download automatically
# Or download manually from: https://github.com/rhasspy/piper/releases
mkdir -p models/tts
# Extract voice files to models/tts/
```

---

## Step 5: First Run (5 minutes)

### 5.1 Manual Start
```bash
cd ~/misbil-bot
source venv/bin/activate
python -m misbil_bot.main
```

### 5.2 Test Interaction
1. Say "Hey Misbil" (or your wake word)
2. Wait for listening indicator
3. Ask a question
4. Wait for response

### 5.3 Check Logs
```bash
tail -f logs/misbil_bot.log
```

---

## Step 6: Auto-Start on Boot (5 minutes)

### 6.1 Create Systemd Service
```bash
sudo nano /etc/systemd/system/misbil-bot.service
```

Add:
```ini
[Unit]
Description=Misbil Bot AI Assistant
After=network.target sound.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/misbil-bot
Environment="PATH=/home/pi/misbil-bot/venv/bin"
ExecStart=/home/pi/misbil-bot/venv/bin/python -m misbil_bot.main
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 6.2 Enable Service
```bash
sudo systemctl daemon-reload
sudo systemctl enable misbil-bot.service
sudo systemctl start misbil-bot.service
```

### 6.3 Check Status
```bash
sudo systemctl status misbil-bot.service
journalctl -u misbil-bot.service -f
```

---

## Troubleshooting

### No Audio Input
```bash
# Test microphone
arecord -d 5 -f cd test.wav
aplay test.wav

# Check devices
arecord -l
```

### No Audio Output
```bash
# Test speaker
speaker-test -t sine -f 1000

# Check devices
aplay -l
```

### Display Not Working
```bash
# Check resolution
tvservice -s

# Check touch
ls -la /dev/input/
```

### Model Loading Fails
- Check model path in `config/config.yaml`
- Verify model file exists: `ls -lh models/llm/`
- Check available RAM: `free -h`
- Use smaller model if RAM limited

### High CPU Usage
- Use smaller models (tiny Whisper, 3B LLM)
- Reduce context window: `llm.n_ctx: 1024`
- Check for other processes: `htop`

### Out of Memory
- Use smaller models
- Reduce context window
- Add swap: `sudo apt install zram-tools`

---

## Next Steps

1. **Customize wake word**: Train your own Porcupine keyword
2. **Fine-tune prompts**: Edit `llm.system_prompt` in config
3. **Add plugins**: See `misbil_bot/plugins/` (future)
4. **Optimize performance**: See `PERFORMANCE.md`
5. **Monitor system**: Use `htop`, `vcgencmd measure_temp`

---

## Performance Tips

1. **Use smaller models** for faster responses
2. **Enable ZRAM swap** for memory management
3. **Add cooling** if overclocking
4. **Monitor temperature** regularly
5. **Disable unnecessary services**

---

## Getting Help

1. Check logs: `logs/misbil_bot.log`
2. Run hardware test: `python scripts/test_hardware.py`
3. Review documentation: `docs/`
4. Check configuration: `config/config.yaml`

---

## Expected Performance

On Raspberry Pi 4 with 3B LLM model:

- **Wake word**: <200ms
- **STT**: 2-5 seconds
- **LLM response**: 5-10 seconds
- **TTS**: 1-2 seconds
- **Total**: 10-20 seconds end-to-end

For faster responses, use:
- `tiny` Whisper model
- 1B or 3B LLM model
- Q4_K_M quantization

---

## Success Checklist

- [ ] Hardware test passes
- [ ] Audio input works
- [ ] Audio output works
- [ ] Display shows UI
- [ ] Wake word detected
- [ ] STT transcribes speech
- [ ] LLM generates responses
- [ ] TTS speaks responses
- [ ] Auto-start on boot works

**Congratulations! Misbil Bot is ready to use!** 🎉

