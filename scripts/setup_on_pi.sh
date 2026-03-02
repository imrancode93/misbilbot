#!/bin/bash
# Setup script to run on Raspberry Pi after code deployment
# Usage: ./scripts/setup_on_pi.sh

set -e

echo "=========================================="
echo "Misbil Bot Setup on Raspberry Pi"
echo "=========================================="

# Check if running on Raspberry Pi
if [ ! -f /proc/device-tree/model ] || ! grep -q "Raspberry Pi" /proc/device-tree/model 2>/dev/null; then
    echo "Warning: This doesn't appear to be a Raspberry Pi"
fi

# Update system
echo ""
echo "Step 1: Updating system packages..."
sudo apt update
sudo apt upgrade -y

# Install required packages
echo ""
echo "Step 2: Installing required packages..."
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
    sox \
    espeak \
    espeak-data

# Create virtual environment
echo ""
echo "Step 3: Creating Python virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
echo ""
echo "Step 4: Upgrading pip..."
pip install --upgrade pip setuptools wheel

# Install Python dependencies
echo ""
echo "Step 5: Installing Python dependencies..."
echo "This may take 10-15 minutes on Raspberry Pi..."
pip install -r requirements.txt

# Create config file if it doesn't exist
echo ""
echo "Step 6: Setting up configuration..."
if [ ! -f "config/config.yaml" ]; then
    cp config/config.example.yaml config/config.yaml
    echo "Created config/config.yaml from example"
    echo "Please edit config/config.yaml with your settings"
fi

# Create necessary directories
echo ""
echo "Step 7: Creating directories..."
mkdir -p models/llm
mkdir -p models/tts
mkdir -p models/wake_word
mkdir -p logs

# Set permissions
chmod +x scripts/*.sh 2>/dev/null || true
chmod +x scripts/*.py 2>/dev/null || true

# Enable I2C if not already enabled
echo ""
echo "Step 8: Checking I2C interface..."
if ! grep -q "dtparam=i2c_arm=on" /boot/config.txt 2>/dev/null; then
    echo "I2C not enabled. Enable it with: sudo raspi-config"
    echo "  Interface Options → I2C → Enable"
fi

echo ""
echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Edit configuration: nano config/config.yaml"
echo "2. Test hardware: python scripts/test_hardware.py"
echo "3. Download models (see docs/SETUP.md)"
echo "4. Run: python -m misbil_bot.main"
echo ""

