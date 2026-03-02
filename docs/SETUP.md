# Misbil Bot Setup Guide

Complete step-by-step setup instructions for Misbil Bot on Raspberry Pi 4.

---

## Prerequisites

- Raspberry Pi 4 (4GB+ RAM)
- All hardware components wired (see `HARDWARE_WIRING.md`)
- microSD card (32GB+) or SSD
- Computer to flash OS and SSH access

---

## Step 1: Install Operating System

### 1.1 Download Raspberry Pi OS

1. Download **Raspberry Pi Imager** from: https://www.raspberrypi.com/software/
2. Insert microSD card into your computer
3. Open Raspberry Pi Imager
4. Click "Choose OS" → Select **"Raspberry Pi OS (64-bit)"**
5. Click "Choose Storage" → Select your microSD card
6. Click the gear icon (⚙️) to configure:
   - **Enable SSH**: ✅
   - **Set username/password**: (remember these!)
   - **Configure WiFi**: (optional, for headless setup)
   - **Set locale**: (timezone, keyboard)
7. Click "Write" and wait for completion

### 1.2 First Boot

1. Insert microSD card into Raspberry Pi
2. Connect power supply
3. Wait 1-2 minutes for first boot
4. Connect via SSH (if headless) or use keyboard/monitor

```bash
ssh pi@raspberrypi.local
# or
ssh pi@<ip-address>
```

---

## Step 2: System Configuration

### 2.1 Update System

```bash
sudo apt update
sudo apt upgrade -y
sudo reboot
```

### 2.2 Enable Required Interfaces

```bash
sudo raspi-config
```

Navigate and enable:
- **Interface Options → I2C → Enable**
- **Interface Options → SPI → Enable** (if using analog sensors)
- **Advanced Options → Audio → Force 3.5mm jack** (or Auto, depending on setup)

### 2.3 Install Essential Packages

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
    python3-pyqt5.qtsvg \
    libsndfile1-dev \
    ffmpeg \
    sox
```

### 2.4 Configure Audio

```bash
# List audio devices
arecord -l
aplay -l

# Set default audio device (if needed)
# Edit /etc/asound.conf or ~/.asoundrc
```

**Test microphone:**
```bash
arecord -d 5 -f cd test.wav
aplay test.wav
```

**Test speaker:**
```bash
speaker-test -t sine -f 1000 -l 1
```

---

## Step 3: Install Misbil Bot

### 3.1 Clone Repository

```bash
cd ~
git clone <your-repo-url> misbil-bot
cd misbil-bot
```

Or if starting fresh:
```bash
cd ~
mkdir misbil-bot
cd misbil-bot
# Copy project files here
```

### 3.2 Create Python Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip setuptools wheel
```

### 3.3 Install Python Dependencies

```bash
pip install -r requirements.txt
```

---

## Step 4: Download AI Models

### 4.1 Wake Word Model (Porcupine)

```bash
# Porcupine requires API key for custom wake words
# For "Hey Misbil", you'll need to train or use generic wake word
# See: https://picovoice.ai/docs/porcupine/

# Install porcupine
pip install pvporcupine

# Download model files (if needed)
mkdir -p models/porcupine
# Place .ppn files here
```

### 4.2 Speech-to-Text Model (Whisper)

```bash
# Install faster-whisper (recommended for Pi)
pip install faster-whisper

# Models are downloaded automatically on first use
# Options: tiny, base, small, medium
# For Pi 4, recommend: tiny or base
```

### 4.3 LLM Model (GGUF)

```bash
mkdir -p models/llm

# Download a GGUF model (example: Llama 3.2 3B)
# From: https://huggingface.co/models?search=gguf
# Recommended for Pi 4: 3B-7B parameter models, Q4_K_M quantization

# Example using huggingface-cli:
pip install huggingface-hub
huggingface-cli download TheBloke/Llama-3.2-3B-Instruct-GGUF \
    llama-3.2-3b-instruct-q4_k_m.gguf \
    --local-dir models/llm
```

**Model Recommendations for Pi 4:**
- **3B models**: Fast, good for real-time
- **7B models**: Better quality, slower
- **Quantization**: Q4_K_M (good balance) or Q5_K_M (better quality)

### 4.4 Text-to-Speech Model (Piper)

```bash
# Install piper-tts
pip install piper-tts

# Download voice model
mkdir -p models/tts
# Download from: https://github.com/rhasspy/piper/releases
# Extract to models/tts/
```

---

## Step 5: Configure Misbil Bot

### 5.1 Create Configuration File

```bash
cp config/config.example.yaml config/config.yaml
nano config/config.yaml
```

Edit configuration:
- Audio device indices
- Model paths
- Wake word settings
- UI preferences

### 5.2 Test Hardware

```bash
python scripts/test_hardware.py
```

This will verify:
- Microphone input
- Speaker output
- Touch display
- I2C sensors (if connected)

---

## Step 6: Run Misbil Bot

### 6.1 Manual Start

```bash
cd ~/misbil-bot
source venv/bin/activate
python -m misbil_bot.main
```

### 6.2 Auto-Start on Boot

Create systemd service:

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

Enable service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable misbil-bot.service
sudo systemctl start misbil-bot.service

# Check status
sudo systemctl status misbil-bot.service

# View logs
journalctl -u misbil-bot.service -f
```

---

## Step 7: Calibrate Touch Display

```bash
# Install calibration tool
sudo apt install xinput-calibrator

# Run calibration
xinput_calibrator

# Follow on-screen instructions
# Save calibration data to: /etc/X11/xorg.conf.d/99-calibration.conf
```

---

## Step 8: Performance Optimization

### 8.1 Overclock (Optional)

Edit `/boot/config.txt`:
```
arm_freq=2000
gpu_freq=750
over_voltage=2
```

**Warning**: May void warranty and increase heat. Monitor temperature.

### 8.2 Increase GPU Memory Split

For display rendering:
```
gpu_mem=128
```

### 8.3 Disable Unnecessary Services

```bash
sudo systemctl disable bluetooth
sudo systemctl disable wifi-powersave
```

### 8.4 Use ZRAM for Swap

```bash
sudo apt install zram-tools
sudo systemctl enable zramswap
```

---

## Troubleshooting

### Audio Issues

```bash
# Check audio devices
arecord -l
aplay -l

# Test audio
speaker-test -t sine -f 1000
arecord -d 5 test.wav && aplay test.wav

# Check ALSA configuration
cat /proc/asound/cards
```

### Display Issues

```bash
# Check display resolution
tvservice -s

# Check touch input
ls -la /dev/input/
xinput list
```

### Model Loading Issues

- Check model file paths in `config/config.yaml`
- Verify model files exist: `ls -lh models/llm/`
- Check available RAM: `free -h`
- Use smaller models if RAM is limited

### Performance Issues

- Monitor CPU: `htop`
- Monitor temperature: `vcgencmd measure_temp`
- Check logs: `journalctl -u misbil-bot.service -n 100`
- Reduce model size or quantization

---

## Next Steps

- Customize wake word
- Add plugins (see `misbil_bot/plugins/`)
- Configure cloud integration (optional)
- Fine-tune LLM prompts

---

## Support

For issues:
1. Check logs: `journalctl -u misbil-bot.service`
2. Run hardware test: `python scripts/test_hardware.py`
3. Review configuration: `config/config.yaml`

