# Performance Optimization Guide for Misbil Bot

## Overview

This guide covers optimization strategies to ensure Misbil Bot runs smoothly on Raspberry Pi 4 hardware.

---

## Hardware Optimization

### 1. **Overclocking** (Optional)

**Warning**: Overclocking may void warranty and increase heat generation.

Edit `/boot/config.txt`:
```
# Moderate overclock (safe for most Pi 4s)
arm_freq=2000
gpu_freq=750
over_voltage=2

# Aggressive overclock (requires good cooling)
# arm_freq=2147
# gpu_freq=800
# over_voltage=6
```

**Monitor temperature:**
```bash
vcgencmd measure_temp
# Keep below 80°C under load
```

### 2. **GPU Memory Split**

For display rendering, allocate more GPU memory:

Edit `/boot/config.txt`:
```
gpu_mem=128  # Default is 64, increase for better graphics
```

### 3. **Cooling**

- **Heatsinks**: Install on CPU and RAM chips
- **Active cooling**: Add a fan for extended use
- **Case ventilation**: Ensure good airflow

### 4. **Storage**

- **Use SSD**: USB 3.0 SSD is faster than microSD
- **Use Class 10+ microSD**: If using microSD, use high-speed card
- **Disable swap on SD**: If using SSD, move swap there

---

## Software Optimization

### 1. **Disable Unnecessary Services**

```bash
# Disable Bluetooth (if not needed)
sudo systemctl disable bluetooth

# Disable WiFi power saving
sudo systemctl disable wpa_supplicant
# Or configure: /etc/network/interfaces

# Disable unnecessary daemons
sudo systemctl disable avahi-daemon  # mDNS
sudo systemctl disable cups          # Printing
```

### 2. **Use ZRAM for Swap**

ZRAM compresses swap in RAM, faster than disk swap:

```bash
sudo apt install zram-tools
sudo systemctl enable zramswap
sudo systemctl start zramswap
```

### 3. **Optimize Python**

**Use PyPy for CPU-intensive tasks** (optional):
```bash
# PyPy may not work with all libraries, test first
sudo apt install pypy3
```

**Optimize NumPy**:
```bash
# Use optimized NumPy builds
pip install numpy --upgrade
```

### 4. **Process Priority**

Run Misbil Bot with higher priority:
```bash
nice -n -10 python -m misbil_bot.main
```

Or in systemd service:
```ini
[Service]
Nice=-10
```

---

## Model Optimization

### 1. **Whisper STT Model Size**

| Model | Size | Speed | Quality | RAM Usage |
|-------|------|-------|---------|-----------|
| tiny  | 39MB | Fast  | Good    | ~100MB    |
| base  | 74MB | Medium| Better  | ~200MB    |
| small | 244MB| Slow  | Best    | ~500MB    |

**Recommendation for Pi 4**: Use `tiny` or `base`

### 2. **LLM Model Selection**

**Recommended models for Pi 4:**

| Model | Parameters | Quantization | RAM | Speed | Quality |
|-------|-----------|--------------|-----|-------|---------|
| Llama 3.2 3B | 3B | Q4_K_M | ~2.5GB | Fast | Good |
| Phi-3 Mini | 3.8B | Q4_K_M | ~2.8GB | Fast | Good |
| Mistral 7B | 7B | Q4_K_M | ~4.5GB | Medium | Better |
| Llama 3.2 1B | 1B | Q4_K_M | ~1GB | Very Fast | Basic |

**Quantization levels:**
- `Q4_K_M`: Good balance (recommended)
- `Q5_K_M`: Better quality, slower
- `Q3_K_M`: Faster, lower quality

**Download optimized models:**
```bash
# From HuggingFace
huggingface-cli download TheBloke/Llama-3.2-3B-Instruct-GGUF \
    llama-3.2-3b-instruct-q4_k_m.gguf \
    --local-dir models/llm
```

### 3. **LLM Context Window**

Reduce context window to save memory:
```yaml
llm:
  n_ctx: 1024  # Default 2048, reduce to 1024 for less RAM
```

### 4. **LLM Threading**

Optimize thread count:
```yaml
llm:
  n_threads: 4  # Match CPU cores (Pi 4 has 4 cores)
```

**Test optimal threads:**
```bash
# Benchmark with different thread counts
time python -c "from llama_cpp import Llama; ..."
```

---

## Audio Optimization

### 1. **Sample Rate**

Lower sample rate = less CPU:
```yaml
audio_input:
  sample_rate: 16000  # 16kHz is sufficient for speech
```

### 2. **Chunk Size**

Larger chunks = less overhead:
```yaml
audio_input:
  chunk_size: 2048  # Increase from 1024
```

### 3. **Audio Buffer**

Increase ALSA buffer to reduce dropouts:
```bash
# Edit /etc/asound.conf or ~/.asoundrc
pcm.!default {
    type hw
    card 0
    buffer_size 4096
    period_size 1024
}
```

---

## UI Optimization

### 1. **Reduce UI Updates**

Update UI less frequently:
```python
# In ui_display.py, throttle updates
UPDATE_THROTTLE = 0.1  # Update max once per 100ms
```

### 2. **Simplify UI**

Remove unnecessary widgets and effects.

### 3. **Use Hardware Acceleration**

Ensure GPU acceleration is enabled:
```bash
# Check
vcgencmd get_mem gpu
```

---

## Memory Management

### 1. **Monitor Memory Usage**

```bash
# Real-time monitoring
watch -n 1 free -h

# Check process memory
ps aux | grep misbil
```

### 2. **Clear Caches**

```bash
# Clear Python caches
find . -type d -name __pycache__ -exec rm -r {} +
find . -type f -name "*.pyc" -delete
```

### 3. **Limit Conversation History**

In `llm_engine.py`, limit history:
```python
# Keep only last N messages
if len(self.conversation_history) > 6:
    self.conversation_history = self.conversation_history[-6:]
```

---

## Benchmarking

### 1. **Measure Response Times**

Add timing to modules:
```python
import time
start = time.time()
# ... processing ...
logger.info(f"Processing took {time.time() - start:.2f}s")
```

### 2. **Profile Code**

Use cProfile:
```bash
python -m cProfile -o profile.stats -m misbil_bot.main
python -m pstats profile.stats
```

### 3. **Monitor System Resources**

```bash
# Install htop
sudo apt install htop
htop

# Monitor temperature
watch -n 1 vcgencmd measure_temp
```

---

## Performance Targets

| Metric | Target | Acceptable |
|--------|--------|------------|
| Wake word latency | <200ms | <500ms |
| STT processing | <2s | <5s |
| LLM response (3B) | <5s | <10s |
| LLM response (7B) | <10s | <20s |
| TTS generation | <1s | <2s |
| Total response | <10s | <20s |
| CPU usage (idle) | <5% | <10% |
| CPU usage (active) | <80% | <95% |
| RAM usage | <4GB | <6GB |
| Temperature | <70°C | <80°C |

---

## Troubleshooting Performance Issues

### Slow LLM Responses

1. Use smaller model (3B instead of 7B)
2. Reduce context window (`n_ctx`)
3. Increase quantization (Q4 instead of Q5)
4. Check CPU throttling: `vcgencmd get_throttled`

### Audio Dropouts

1. Increase audio buffer size
2. Reduce sample rate
3. Check for other processes using audio

### High CPU Usage

1. Check running processes: `htop`
2. Disable unnecessary services
3. Reduce model sizes
4. Check for background tasks

### Memory Issues

1. Use smaller models
2. Reduce context window
3. Clear conversation history more frequently
4. Add swap space (ZRAM recommended)

---

## Advanced Optimizations

### 1. **Use Model Quantization**

Convert models to lower precision:
```bash
# Use llama.cpp quantization tools
./quantize model.gguf model_q4.gguf Q4_K_M
```

### 2. **Batch Processing**

Process multiple requests together (if applicable).

### 3. **Caching**

Cache common responses or transcriptions.

### 4. **Async Processing**

Ensure all I/O is async to avoid blocking.

---

## Monitoring Script

Create `scripts/monitor_performance.py`:

```python
import time
import subprocess
import psutil

while True:
    # CPU
    cpu = psutil.cpu_percent(interval=1)
    
    # Memory
    mem = psutil.virtual_memory()
    
    # Temperature
    temp = subprocess.check_output(['vcgencmd', 'measure_temp']).decode()
    
    print(f"CPU: {cpu}% | RAM: {mem.percent}% | Temp: {temp.strip()}")
    time.sleep(5)
```

---

## Summary

**Quick wins:**
1. Use `tiny` Whisper model
2. Use 3B Q4_K_M LLM model
3. Enable ZRAM swap
4. Disable unnecessary services
5. Add cooling

**For best performance:**
1. Overclock (with cooling)
2. Use SSD storage
3. Optimize model sizes
4. Fine-tune threading
5. Monitor and adjust

