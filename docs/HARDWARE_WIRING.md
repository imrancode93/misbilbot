# Hardware Wiring Guide for Misbil Bot

## Component Overview

### Required Components
1. **Raspberry Pi 4** (4GB+ RAM recommended)
2. **4-inch HDMI Capacitive Touch Display** (720×720)
3. **USB Microphone**
4. **Speaker** (4-8Ω, 3-5W)
5. **PAM8403 Amplifier Module**
6. **Power Supply** (5V 3A USB-C for Pi 4)
7. **microSD Card** (32GB+ Class 10) or **SSD** (via USB 3.0)

### Optional Components
- **ENS160 Air Quality Sensor** (I2C)
- **Light Sensor** (analog or I2C)
- **Cooling Fan** (for extended use)

---

## Wiring Diagram

```
┌─────────────────────────────────────────────────────────┐
│                    Raspberry Pi 4                        │
│                                                           │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │  HDMI    │  │   USB    │  │   USB    │              │
│  │  Port    │  │   Port   │  │   Port   │              │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘              │
│       │             │             │                     │
│       │             │             │                     │
│  ┌────▼─────────────▼─────────────▼─────┐              │
│  │  GPIO Pins (40-pin header)           │              │
│  │  ┌──┐ ┌──┐ ┌──┐ ┌──┐ ┌──┐           │              │
│  │  │  │ │  │ │  │ │  │ │  │           │              │
│  │  └──┘ └──┘ └──┘ └──┘ └──┘           │              │
│  └────┬──────────────────────────────────┘              │
└───────┼─────────────────────────────────────────────────┘
        │
        ├─────────────────┬─────────────────┬──────────────┐
        │                 │                 │             │
        ▼                 ▼                 ▼             ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────┐
│ Touch Display│  │ USB Mic      │  │ PAM8403      │  │ ENS160   │
│ (HDMI)       │  │              │  │ Amplifier    │  │ Sensor   │
│              │  │              │  │              │  │ (I2C)    │
│ • HDMI       │  │ • USB-A      │  │ • VCC → 5V   │  │ • VCC    │
│ • USB (touch)│  │ • Plug & Play│  │ • GND → GND  │  │ • GND    │
│ • Power      │  │              │  │ • IN+ → GPIO │  │ • SDA    │
│              │  │              │  │ • IN- → GPIO │  │ • SCL    │
│              │  │              │  │ • OUT+ → Spk │  │          │
│              │  │              │  │ • OUT- → Spk │  │          │
└──────────────┘  └──────────────┘  └──────────────┘  └──────────┘
```

---

## Detailed Connections

### 1. Touch Display (HDMI)

**Connection:**
- **HDMI Cable**: Connect display's HDMI input to Pi's HDMI port
- **USB Cable**: Connect display's USB to Pi's USB port (for touch input)
- **Power**: Display may have separate power adapter or USB power

**Configuration:**
- Display resolution: 720×720
- Touch input: Usually `/dev/input/touchscreen` or `/dev/input/eventX`

**Verification:**
```bash
# Check display
tvservice -s

# Check touch input
ls -la /dev/input/
cat /proc/bus/input/devices
```

---

### 2. USB Microphone

**Connection:**
- Plug USB microphone into any USB port on Raspberry Pi
- No additional wiring needed

**Configuration:**
```bash
# List audio devices
arecord -l

# Test recording
arecord -d 5 -f cd test.wav
aplay test.wav
```

**Device Path:**
- Usually appears as `/dev/snd/pcmC*D*c` or via ALSA device name
- Python will use device index (e.g., `device=1`)

---

### 3. Speaker + PAM8403 Amplifier

**PAM8403 Pinout:**
```
PAM8403 Module:
┌─────────────┐
│ VCC  GND    │ ← Power (5V, GND)
│ IN+  IN-    │ ← Audio input (from Pi GPIO)
│ OUT+ OUT-   │ → Speaker wires
└─────────────┘
```

**Wiring Steps:**

1. **Power PAM8403:**
   - `VCC` → Raspberry Pi `5V` (Pin 2 or 4)
   - `GND` → Raspberry Pi `GND` (Pin 6, 9, 14, 20, 25, 30, 34, or 39)

2. **Audio Input (I2S or PWM):**
   
   **Option A: I2S (Recommended for better quality)**
   - `IN+` → GPIO 18 (PWM0) or GPIO 19 (PCM_FS)
   - `IN-` → GND
   - Requires I2S configuration in `/boot/config.txt`
   
   **Option B: PWM (Simpler)**
   - `IN+` → GPIO 18 (hardware PWM)
   - `IN-` → GND

3. **Speaker Output:**
   - `OUT+` → Speaker positive terminal
   - `OUT-` → Speaker negative terminal
   - Speaker: 4-8Ω impedance, 3-5W power

**I2S Configuration:**
Add to `/boot/config.txt`:
```
dtparam=i2s=on
dtoverlay=i2s-mmap
```

**Verification:**
```bash
# Test audio output
speaker-test -t sine -f 1000 -l 1 -c 2
```

---

### 4. ENS160 Air Quality Sensor (Optional)

**Connection (I2C):**
- `VCC` → Raspberry Pi `3.3V` (Pin 1 or 17)
- `GND` → Raspberry Pi `GND` (Pin 6, 9, 14, etc.)
- `SDA` → Raspberry Pi `GPIO 2` (Pin 3) - I2C Data
- `SCL` → Raspberry Pi `GPIO 3` (Pin 5) - I2C Clock

**Enable I2C:**
```bash
sudo raspi-config
# Interface Options → I2C → Enable
```

**Verification:**
```bash
# Check I2C devices
i2cdetect -y 1
# Should show ENS160 address (typically 0x53)
```

---

### 5. Light Sensor (Optional)

**If using I2C light sensor:**
- Same I2C bus as ENS160 (shared SDA/SCL)
- Different I2C address

**If using analog sensor:**
- Requires ADC (MCP3008) via SPI
- More complex wiring

---

## Power Considerations

### Power Requirements

| Component | Current Draw | Notes |
|-----------|--------------|-------|
| Raspberry Pi 4 | ~600mA (idle) | Up to 1.2A under load |
| Touch Display | ~200-500mA | Depends on brightness |
| USB Microphone | ~50-100mA | Low power |
| PAM8403 | ~50-200mA | Depends on volume |
| **Total** | **~1-2A** | **Use 3A supply for safety** |

### Power Supply Recommendations
- **Minimum**: 5V 3A USB-C power supply
- **Recommended**: 5V 3.5A+ for headroom
- **Quality**: Use official Raspberry Pi power supply or high-quality alternative

### Power Distribution
- Pi 4 can power USB devices (up to 1.2A total)
- PAM8403 can share Pi's 5V rail
- Consider external 5V supply for PAM8403 if using high-power speaker

---

## GPIO Pin Reference

### Recommended GPIO Usage

| GPIO | Function | Component |
|------|----------|-----------|
| 2 (SDA) | I2C Data | ENS160, Light Sensor |
| 3 (SCL) | I2C Clock | ENS160, Light Sensor |
| 18 | PWM/I2S | PAM8403 Audio |
| 5V | Power | PAM8403 VCC |
| GND | Ground | Multiple components |

**Note**: Avoid using GPIO 14/15 (UART) if you need serial console.

---

## Physical Assembly Tips

1. **Mounting**:
   - Use standoffs to mount Pi in case
   - Ensure good ventilation (add fan if needed)
   - Keep cables organized to avoid interference

2. **Cable Management**:
   - Use short cables to reduce interference
   - Keep audio cables away from power cables
   - Use shielded cables for audio if possible

3. **Heat Management**:
   - Add heatsinks to Pi 4 (especially if overclocking)
   - Consider active cooling fan for extended use
   - Monitor temperature: `vcgencmd measure_temp`

4. **Display Mounting**:
   - Secure display to prevent movement
   - Ensure USB cable for touch is properly connected
   - Calibrate touchscreen after assembly

---

## Troubleshooting

### No Audio Output
- Check PAM8403 power (LED should light up)
- Verify GPIO connections
- Check I2S/PWM configuration in `/boot/config.txt`
- Test with `speaker-test` command

### Touch Not Working
- Verify USB connection for touch
- Check `/dev/input/` devices
- Calibrate touchscreen: `xinput_calibrator`

### Microphone Not Detected
- List devices: `arecord -l`
- Check USB connection
- Test with: `arecord -d 5 test.wav`

### I2C Sensors Not Found
- Enable I2C: `sudo raspi-config`
- Check connections (SDA/SCL)
- Verify power (3.3V, not 5V for most sensors)
- Run `i2cdetect -y 1`

---

## Next Steps

After wiring is complete:
1. Boot Raspberry Pi OS
2. Verify all hardware in `docs/SETUP.md`
3. Run hardware test script: `scripts/test_hardware.py`
4. Proceed with software installation

