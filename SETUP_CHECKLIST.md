# Misbil Bot Setup Checklist

## ✅ Already Completed
- [x] Audio devices configured (input: 2, output: 1)
- [x] LLM model downloaded (Llama 3.2 3B Instruct Q4_K_M)
- [x] Hardware tested (audio, touch working)
- [x] Config optimized for Pi 5
- [x] Porcupine access key configured
- [x] Custom wake word "Hey Misbil" (misbil.ppn) added
- [x] Google Calendar integration enabled
- [x] Calendar plugin created and configured
- [x] Timer plugin enabled
- [x] GIF animations added (state-based animations)

---

## 🔑 Required Keys & Configuration

### 1. **Porcupine Access Key** (For Wake Word Detection)
   - **Status**: ✅ CONFIGURED
   - **Custom Wake Word**: ✅ "Hey Misbil" (misbil.ppn) configured
   - **Location**: models/porcupine/misbil.ppn

---

## 📦 Optional but Recommended

### 2. **PyQt5 Installation** (For UI Display)
   - **Status**: ❌ NOT INSTALLED (UI disabled)
   - **How to install**:
     ```bash
     source venv/bin/activate
     pip install PyQt5
     ```
   - **Required for**: Touchscreen display interface
   - **Note**: Can run without UI, but you won't see status/messages on screen

---

## 🔧 Optional Configuration

### 3. **Custom Wake Word File** (Optional)
   - **Status**: ✅ COMPLETED - "Hey Misbil" custom wake word configured
   - **Location**: models/porcupine/misbil.ppn
   - **Config**: Already set in config.yaml

### 4. **Piper TTS Voice Model** (Optional)
   - **Status**: ✅ Auto-downloads on first use
   - **Current voice**: `en_US-lessac-medium`
   - **To change voice**: Edit `config/config.yaml`:
     ```yaml
     tts:
       voice: "en_US-lessac-medium"  # Change to desired voice
     ```
   - **Available voices**: https://github.com/rhasspy/piper/releases

### 5. **Whisper Model Path** (Optional)
   - **Status**: ✅ Auto-downloads on first use
   - **Current model**: `tiny` (fastest, good for Pi 5)
   - **To use local model**:
     ```yaml
     stt:
       model_path: "/path/to/whisper/model"
     ```

### 6. **Cloud Integration** (Optional)
   - **Status**: ✅ ENABLED
   - **Google Calendar**: ✅ Configured
   - **Project ID**: misbilaibot
   - **Credentials**: credentials.json
   - **Calendar Plugin**: ✅ Created and enabled

---

## 🎯 Quick Setup Commands

### Get Porcupine Access Key:
1. Visit: https://console.picovoice.ai/
2. Sign up (free)
3. Create access key
4. Add to `config/config.yaml`:
   ```bash
   nano config/config.yaml
   # Find wake_word section and add:
   access_key: "YOUR_KEY_HERE"
   ```

### Install PyQt5:
```bash
cd /home/misbil/misbil-bot
source venv/bin/activate
pip install PyQt5
```

### Test Full System:
```bash
cd /home/misbil/misbil-bot
source venv/bin/activate
python -m misbil_bot.main
```

---

## 📋 Priority Order

1. **HIGH PRIORITY** (For basic functionality):
   - ✅ Already done: Audio, LLM model, config
   - ✅ **Porcupine access key** - Configured
   - ✅ **Custom wake word** - "Hey Misbil" configured
   - ✅ **Google Calendar** - Enabled and configured
   - ⚠️ **PyQt5** - Needed for display (optional but recommended)

2. **MEDIUM PRIORITY** (For better experience):
   - ✅ Custom wake word - "Hey Misbil" configured
   - ✅ GIF animations - State-based animations added
   - Different TTS voice (if you don't like the default)

3. **LOW PRIORITY** (Optional features):
   - ✅ Cloud integration - Google Calendar enabled
   - ✅ Calendar plugin - Created and working
   - ✅ Timer plugin - Enabled
   - Custom Whisper model path
   - Plugin-specific configurations

---

## 🚀 Next Steps

1. ✅ **Porcupine access key** - Already configured
2. ✅ **Custom wake word** - "Hey Misbil" configured
3. ✅ **Google Calendar** - Enabled and working
4. ⚠️ **Install PyQt5** if you want the display to work: `pip install PyQt5`
5. **Run the bot**: `python -m misbil_bot.main`
6. **Test wake word detection** - Say "Hey Misbil" to activate
7. **Test calendar integration** - Ask "What's on my calendar?"

---

## 📝 Notes

- **Wake word detection** will work without access key if you use offline Porcupine, but you need the key for most features
- **UI display** is optional - the bot can run headless via SSH
- **First run** will download Whisper model (~75MB) - this is automatic
- **Piper TTS voice** downloads automatically on first use
- All models are stored locally - no internet needed after initial setup

