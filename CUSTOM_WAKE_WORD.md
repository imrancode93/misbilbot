# How to Set Up "Hey Misbil" Custom Wake Word

## Current Status
✅ Porcupine access key configured  
⚠️ Currently using built-in keyword: **"jarvis"** (as placeholder)

## To Use "Hey Misbil" as Wake Word

Since "hey misbil" is not a built-in Porcupine keyword, you need to create a custom keyword file (.ppn).

### Step 1: Create Custom Keyword
1. Go to **Picovoice Console**: https://console.picovoice.ai/
2. Sign in with your account (same one you got the access key from)
3. Navigate to **"Porcupine"** → **"Create Keyword"**
4. Enter **"hey misbil"** as the keyword phrase
5. Select your platform: **Linux (ARM64)** for Raspberry Pi 5
6. Download the `.ppn` file

### Step 2: Save the Keyword File
```bash
# Create directory for keyword files
mkdir -p models/porcupine

# Copy your downloaded .ppn file here
# Example: cp ~/Downloads/hey-misbil_linux_arm64.ppn models/porcupine/
```

### Step 3: Update Config
Edit `config/config.yaml`:
```yaml
wake_word:
  keyword_path: "models/porcupine/hey-misbil_linux_arm64.ppn"  # Path to your .ppn file
  keyword: "jarvis"  # This will be ignored when keyword_path is set
  access_key: "3hlDBBn60oKpNL0NxVKZFcQsbPGzgf+89s+fQ9exVfqYM1yH5Nc+nQ=="
  sensitivity: 0.5
```

### Step 4: Test
```bash
python -m misbil_bot.main
```

Now say **"Hey Misbil"** to activate the bot!

---

## Alternative: Use Similar Built-in Keyword

If you don't want to create a custom keyword, you can use a similar built-in keyword:

**Available built-in keywords:**
- `jarvis` - Similar feel to "hey misbil"
- `hey barista` - Two-word phrase like "hey misbil"
- `hey google` - Two-word phrase
- `hey siri` - Two-word phrase
- `computer` - Single word
- `alexa` - Single word

**To change built-in keyword**, edit `config/config.yaml`:
```yaml
wake_word:
  keyword: "hey barista"  # Change this to any built-in keyword
```

---

## Notes
- Custom keywords are **free** to create in Picovoice Console
- The `.ppn` file is platform-specific (Linux ARM64 for Pi 5)
- Built-in keywords work immediately, no download needed
- Sensitivity can be adjusted (0.0-1.0) - higher = more sensitive but more false positives

