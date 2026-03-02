# Viam Reference Code Analysis

## Overview

This document analyzes the Viam-based Pomodoro Bot reference code to understand patterns and features, while maintaining that **Misbil Bot is built from scratch without Viam dependencies**.

---

## Reference Code Structure

### Key Components in Viam Code

1. **Wake Word Detection** - Porcupine (same as ours)
2. **Speech-to-Text** - Google Speech Recognition (we use Whisper offline)
3. **Text-to-Speech** - gTTS (we use Piper offline)
4. **LLM** - Viam Chat service (we use llama.cpp)
5. **UI** - tkinter (we use PyQt5)
6. **Video Display** - OpenCV + tkinter (we use PyQt5)
7. **Intent Recognition** - Regex + LLM (similar pattern)
8. **Sensors** - ENS160, TEMT6000 via Viam (we can use directly)
9. **Calendar** - Google Calendar via Viam (we can use directly)
10. **Timer** - Custom pomodoro timer (similar concept)

---

## Feature Comparison

| Feature | Viam Code | Misbil Bot | Notes |
|---------|-----------|------------|-------|
| Wake Word | Porcupine | Porcupine | ✅ Same |
| STT | Google (cloud) | Whisper (offline) | ✅ Better (offline) |
| TTS | gTTS (cloud) | Piper (offline) | ✅ Better (offline) |
| LLM | Viam Chat (cloud) | llama.cpp (offline) | ✅ Better (offline) |
| UI Framework | tkinter | PyQt5 | ✅ Better (modern) |
| Video | OpenCV + tkinter | PyQt5 (can add) | ⚠️ Can add |
| Intent Recognition | Regex + LLM | Can add | ⚠️ Can add |
| Sensors | Viam services | Direct I2C/GPIO | ✅ Direct access |
| Calendar | Viam service | Direct API | ✅ Direct access |
| Timer | Custom | Can add | ⚠️ Can add |

---

## Patterns to Adopt (Without Viam)

### 1. Intent Recognition Pattern

**Viam Approach:**
```python
INTENT_PATTERNS = [
    {"name": "set_pomodoro", "pattern": r"(?:start|begin) (?:pomodoro|timer) for (\d+) minutes"},
    {"name": "show_calendar", "pattern": r"(?:show|display) (?:calendar|events)"},
]

# Try regex first, fallback to LLM
intent = extract_intent_regex(text) or await extract_intent_llm(text)
```

**Our Approach (to implement):**
- Similar pattern but using our LLM engine
- Can add intent recognition module
- Use regex for common commands, LLM for complex ones

### 2. Video/Animation Display

**Viam Approach:**
- Uses OpenCV to play video animations
- Different videos for different states (blink, speaking, yellow, red, black)
- Fullscreen tkinter window

**Our Approach:**
- Can add video support to PyQt5 UI
- Use QMediaPlayer for video playback
- Display animations based on state

### 3. Sensor-Based State Changes

**Viam Approach:**
```python
if 500 <= eco2 < 750:
    new_video = "animations/yellow.mp4"
elif eco2 >= 750:
    new_video = "animations/red.mp4"
if light < 10:
    new_video = "animations/black.mp4"
```

**Our Approach:**
- Can add sensor monitoring module
- Update UI based on sensor readings
- Publish sensor events to event bus

### 4. Calendar Integration

**Viam Approach:**
- Uses Viam Generic service to call calendar API
- Checks for upcoming meetings
- Shows notifications

**Our Approach:**
- Can add calendar plugin
- Direct Google Calendar API (no Viam needed)
- Use same notification pattern

### 5. Notification System

**Viam Approach:**
- Creates tkinter Toplevel window for notifications
- Fullscreen overlay
- Dismissible

**Our Approach:**
- Can add notification widget to PyQt5 UI
- Similar overlay pattern
- Event-driven notifications

---

## Code Patterns We Can Adopt

### 1. Async Event Handling

**Viam Pattern:**
```python
async def handle_voice_commands(assistant, app):
    while True:
        await assistant.wait_for_wake_word()
        asyncio.create_task(assistant.process_voice_command(app))
```

**Our Pattern (already similar):**
- Event bus handles this
- Modules subscribe to events
- Async task management

### 2. State-Based Video/Animation

**Viam Pattern:**
- Different video files for different states
- Smooth transitions

**Our Approach:**
- Can add animation states to UI module
- Use QMovie for GIF animations
- Or QMediaPlayer for video

### 3. Intent Extraction

**Viam Pattern:**
```python
async def _get_intent(self, text):
    return self._extract_intent_regex(text) or await self._extract_intent_llm(text)
```

**Our Approach:**
- Can create intent recognition module
- Use regex for common patterns
- Use LLM for complex extraction

---

## Features to Add to Misbil Bot

### 1. Intent Recognition Module

Create `misbil_bot/modules/intent_recognition.py`:
- Regex patterns for common commands
- LLM-based extraction for complex intents
- Intent handler registry

### 2. Animation/Video Support

Enhance UI module:
- Support for video animations
- State-based animations (idle, listening, thinking, speaking)
- Sensor-based visual feedback

### 3. Sensor Monitoring Module

Create `misbil_bot/modules/sensor_monitor.py`:
- ENS160 air quality monitoring
- Light sensor monitoring
- Publish sensor events
- Update UI based on readings

### 4. Calendar Plugin

Create `misbil_bot/plugins/calendar.py`:
- Google Calendar integration
- Event notifications
- Meeting reminders
- Direct API access (no Viam)

### 5. Timer Plugin

Create `misbil_bot/plugins/timer.py`:
- Pomodoro timer
- Countdown display
- Audio/visual alerts
- Voice commands

---

## Implementation Notes

### What We Keep
- ✅ Porcupine wake word (same)
- ✅ Intent recognition pattern
- ✅ Sensor monitoring concept
- ✅ Calendar integration concept
- ✅ Timer functionality concept
- ✅ Notification system concept

### What We Change
- ❌ Remove Viam dependencies
- ✅ Use offline STT (Whisper)
- ✅ Use offline TTS (Piper)
- ✅ Use offline LLM (llama.cpp)
- ✅ Use PyQt5 instead of tkinter
- ✅ Direct sensor access (I2C/GPIO)
- ✅ Direct calendar API

### What We Add
- ✅ Event-driven architecture
- ✅ Plugin system
- ✅ Better error handling
- ✅ Modular design
- ✅ Configuration system

---

## Migration Path

### Step 1: Core Functionality
- ✅ Wake word (done)
- ✅ STT (done)
- ✅ LLM (done)
- ✅ TTS (done)
- ✅ UI (done)

### Step 2: Enhanced Features
- ⚠️ Intent recognition (to add)
- ✅ Animation support (GIF animations added for state-based display)
- ⚠️ Sensor monitoring (to add)

### Step 3: Plugins
- ✅ Calendar plugin (created and enabled)
- ✅ Timer plugin (enabled)
- ⚠️ Notification system (to add)

---

## Key Differences Summary

| Aspect | Viam Code | Misbil Bot |
|--------|-----------|------------|
| **Architecture** | Viam services | Event-driven modules |
| **Dependencies** | Viam SDK, cloud services | Pure Python, offline |
| **STT** | Google (cloud) | Whisper (offline) |
| **TTS** | gTTS (cloud) | Piper (offline) |
| **LLM** | Viam Chat (cloud) | llama.cpp (offline) |
| **UI** | tkinter | PyQt5 |
| **Sensors** | Viam services | Direct I2C/GPIO |
| **Calendar** | Viam service | Direct API |
| **Extensibility** | Viam components | Plugin system |

---

## Conclusion

The Viam reference code provides excellent patterns for:
- Intent recognition
- State management
- Sensor integration
- Calendar functionality
- Timer features

However, **Misbil Bot improves upon it by**:
- ✅ Being fully offline
- ✅ Having no vendor lock-in
- ✅ Using modern UI framework
- ✅ Having better architecture (event-driven)
- ✅ Being more extensible (plugin system)

We can adopt the good patterns while maintaining our independence from Viam.

---

## Next Steps

1. **Add Intent Recognition Module** - Implement regex + LLM pattern
2. ✅ **Enhance UI with Animations** - GIF animations added for state-based display
3. **Add Sensor Monitoring** - Direct I2C sensor access
4. ✅ **Create Calendar Plugin** - Google Calendar API integration complete
5. ✅ **Create Timer Plugin** - Pomodoro timer functionality enabled

All without Viam dependencies! 🎉

## Completed Features

- ✅ Wake word detection with custom "Hey Misbil" keyword
- ✅ Google Calendar integration with event monitoring
- ✅ Calendar plugin for voice queries and notifications
- ✅ Timer plugin for Pomodoro and general timers
- ✅ GIF animations for state-based UI display

