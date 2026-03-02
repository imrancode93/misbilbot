# Misbil Bot System Architecture

## High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        MISBIL BOT SYSTEM                         │
└─────────────────────────────────────────────────────────────────┘

┌──────────────────┐
│  Hardware Layer  │
├──────────────────┤
│  • USB Mic       │
│  • Speaker       │
│  • Touch Display │
│  • Sensors       │
└────────┬─────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    System Controller (Main Loop)                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Event Bus (asyncio-based message queue)                 │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────┬─────────────────────────────────────────────────────────┘
         │
         ├─────────────────┬─────────────────┬──────────────────┐
         ▼                 ▼                 ▼                  ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ Audio Input  │  │ Wake Word    │  │ Speech-to-  │  │ LLM Engine   │
│   Module     │  │  Detector    │  │    Text     │  │  (GGUF)      │
│              │  │              │  │             │  │              │
│ • Records    │  │ • Porcupine  │  │ • Whisper   │  │ • llama.cpp  │
│ • Buffers    │  │   (offline)  │  │   (offline) │  │ • GGUF model │
│ • Streams    │  │ • Triggers   │  │ • Converts   │  │ • Inference  │
│              │  │   events     │  │   audio→text │  │ • Response   │
└──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘
       │                 │                 │                 │
       └─────────────────┴─────────────────┴─────────────────┘
                                    │
                                    ▼
                          ┌─────────────────┐
                          │  Text-to-Speech │
                          │     Module      │
                          │                 │
                          │ • piper/coqui   │
                          │ • Offline TTS   │
                          │ • Audio output  │
                          └────────┬────────┘
                                   │
                                   ▼
                          ┌─────────────────┐
                          │   UI Display    │
                          │     Module      │
                          │                 │
                          │ • PyQt5/PySide2 │
                          │ • Touch events  │
                          │ • Status display│
                          └─────────────────┘
```

## Component Breakdown

### 1. **System Controller** (Main Orchestrator)
- **Purpose**: Central event loop and state management
- **Responsibilities**:
  - Initialize all modules
  - Manage event bus
  - Handle module lifecycle
  - Coordinate inter-module communication
  - Error handling and recovery

### 2. **Event Bus** (Message Queue)
- **Purpose**: Decoupled communication between modules
- **Events**:
  - `wake_word_detected`
  - `audio_ready`
  - `transcription_complete`
  - `llm_response_ready`
  - `tts_complete`
  - `ui_update_request`

### 3. **Audio Input Module**
- **Purpose**: Continuous audio capture
- **Technology**: PyAudio / sounddevice
- **Features**:
  - Circular buffer for audio streaming
  - Configurable sample rate (16kHz recommended)
  - Automatic gain control (optional)

### 4. **Wake Word Detector**
- **Purpose**: Detect activation phrase ("Hey Misbil")
- **Technology**: Porcupine (Picovoice) - offline
- **Features**:
  - Low-power continuous listening
  - Custom wake word training (optional)
  - Emits `wake_word_detected` event

### 5. **Speech-to-Text (STT)**
- **Purpose**: Convert speech to text
- **Technology**: Whisper.cpp (offline) or faster-whisper
- **Features**:
  - Processes audio after wake word
  - Supports multiple languages
  - Configurable model size (tiny/base/small)

### 6. **LLM Engine**
- **Purpose**: Generate intelligent responses
- **Technology**: llama.cpp with GGUF models
- **Features**:
  - Loads GGUF models (e.g., Llama 3.2 3B, Phi-3, Mistral)
  - Context management
  - Streaming responses
  - Temperature/sampling controls

### 7. **Text-to-Speech (TTS)**
- **Purpose**: Convert text to speech
- **Technology**: Piper TTS or Coqui TTS (offline)
- **Features**:
  - Natural-sounding voices
  - Multiple voice options
  - Low latency

### 8. **UI Display Module**
- **Purpose**: Touchscreen interface
- **Technology**: PyQt5 or PySide2
- **Features**:
  - Status indicators (listening, thinking, speaking)
  - Touch interactions
  - Visual feedback
  - Settings menu

---

## Data Flow

### Normal Interaction Flow

```
1. Audio Input → Continuous recording
2. Wake Word Detector → Monitors audio stream
3. [User says "Hey Misbil"]
4. Wake Word Detector → Emits "wake_word_detected" event
5. Audio Input → Starts recording command (5-10 seconds)
6. STT Module → Processes audio → Text
7. LLM Engine → Processes text → Response
8. TTS Module → Converts response to speech
9. Audio Output → Plays speech
10. UI Display → Updates status throughout
```

### Error Handling Flow

```
1. Module error detected
2. System Controller → Logs error
3. System Controller → Attempts recovery
4. UI Display → Shows error status
5. System continues (graceful degradation)
```

---

## Module Communication Pattern

### Event-Driven Architecture

All modules communicate via the event bus:

```python
# Example: Wake word detected
event_bus.publish("wake_word_detected", {
    "timestamp": time.time(),
    "confidence": 0.95
})

# Example: STT result
event_bus.publish("transcription_complete", {
    "text": "What's the weather?",
    "confidence": 0.87
})
```

### Benefits:
- **Decoupling**: Modules don't directly depend on each other
- **Testability**: Easy to mock events
- **Extensibility**: New modules can subscribe to events
- **Debugging**: Centralized event logging

---

## Resource Management

### Memory Allocation
- **Audio buffers**: ~2MB (circular buffer)
- **LLM model**: 2-8GB (depending on model size)
- **STT model**: 100-500MB
- **TTS model**: 50-200MB
- **UI**: ~100MB

### CPU Usage
- **Idle**: <5% (wake word detection only)
- **Active**: 50-80% (during LLM inference)
- **Optimization**: Use threading/async for parallel processing

### Storage
- **OS**: ~4GB
- **Models**: 5-15GB (depending on model sizes)
- **Logs**: ~100MB/month

---

## Plugin System Architecture

```
misbil_bot/
├── plugins/
│   ├── base.py          # Base plugin class
│   ├── weather.py       # Example: Weather plugin
│   ├── timer.py         # Example: Timer plugin
│   └── calendar.py      # Example: Calendar plugin
```

Plugins can:
- Subscribe to events
- Register commands
- Extend LLM context
- Add UI elements

---

## Security Considerations

1. **Local-only by default**: No network access unless explicitly enabled
2. **No cloud dependencies**: All processing local
3. **Secure model storage**: Models stored locally, not transmitted
4. **Optional encryption**: Can encrypt sensitive data at rest

---

## Future Extensibility

### Optional Cloud Integration Points
- **LLM fallback**: Use cloud LLM if local model unavailable
- **Model updates**: Download newer models
- **Backup/sync**: Optional cloud backup of settings
- **Remote access**: Optional SSH/API access

All cloud features are **opt-in** and the system remains functional offline.

---

## Performance Targets

- **Wake word latency**: <200ms
- **STT processing**: <2 seconds for 5-second audio
- **LLM response**: 2-10 seconds (depending on model)
- **TTS generation**: <1 second
- **Total response time**: 5-15 seconds end-to-end

---

## Technology Stack Summary

| Component | Technology | License |
|-----------|-----------|---------|
| Audio I/O | PyAudio / sounddevice | MIT |
| Wake Word | Porcupine (Picovoice) | Apache 2.0 |
| STT | Whisper.cpp / faster-whisper | MIT |
| LLM | llama.cpp + GGUF | MIT |
| TTS | Piper TTS / Coqui TTS | MIT |
| UI | PyQt5 / PySide2 | GPL / LGPL |
| Event Bus | Custom (asyncio) | MIT |
| Config | YAML / JSON | N/A |

All technologies are open-source and offline-capable.

