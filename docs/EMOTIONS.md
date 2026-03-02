# Emotion System

## Overview

Misbil Bot now supports emotion-based animations and expressions! The bot shows different emotions based on its state and interactions.

## Emotion States

### Current Emotions

1. **😊 Happy** - Default idle state, when speaking, after completing tasks
2. **🤩 Excited** - When wake word is detected! Shows enthusiasm
3. **🤔 Thoughtful** - When processing/thinking about your question
4. **😟 Sad** - When errors occur
5. **😐 Neutral** - Fallback state
6. **😉 Wink** - Playful interactions (future)
7. **😲 Surprised** - Unexpected events (future)

## Emotion Mapping

| Status | Emotion | Display |
|--------|---------|---------|
| `idle` | 😊 Happy | "😊 Ready" |
| `listening` | 🤩 Excited | "👂 Listening..." |
| `thinking` | 🤔 Thoughtful | "🤔 Thinking..." |
| `speaking` | 😊 Happy | "💬 Speaking..." |
| `error` | 😟 Sad | "😟 Error" |

## How It Works

1. **Wake Word Detected** → Shows **🤩 Excited** emotion
2. **Recording Your Question** → Stays **🤩 Excited**
3. **Processing Question** → Changes to **🤔 Thoughtful**
4. **Speaking Response** → Changes to **😊 Happy**
5. **Back to Idle** → Returns to **😊 Happy**

## Animation Support

The UI supports **MP4 videos** and **GIF animations**:

### 1. MP4 Video Animations (Priority)
- `yellow.mp4` → **Excited emotion** / **Listening state** (plays when wake word detected!)
- `speaking.mp4` → **Speaking state**
- `blink.mp4` → **Happy emotion** / **Idle state**
- `red.mp4` → **Sad emotion** / **Error state**
- `black.mp4` → **Neutral emotion** / **Idle state**

### 2. GIF Animations (Fallback)
- `idle.gif` - Idle animation
- `listening.gif` - Listening animation
- `thinking.gif` - Thinking animation
- `speaking.gif` - Speaking animation
- `error.gif` - Error animation
- `emotion_happy.gif` - Happy emotion animation
- `emotion_excited.gif` - Excited emotion animation
- `emotion_thoughtful.gif` - Thoughtful emotion animation
- `emotion_sad.gif` - Sad emotion animation
- `emotion_wink.gif` - Wink emotion animation
- `emotion_surprised.gif` - Surprised emotion animation

### Priority
1. **MP4 videos** are loaded first and take priority
2. **Emotion animations** (GIF or video) are shown first (if available)
3. **State animations** (GIF or video) are shown as fallback
4. **Emoji** is shown if no animations are available

## Adding Your Own Animations

1. Create GIF files in `animations/` directory:
   - For states: `idle.gif`, `listening.gif`, etc.
   - For emotions: `emotion_happy.gif`, `emotion_excited.gif`, etc.

2. The bot will automatically load and use them!

## Example Flow

```
Idle: 😊 Happy → "😊 Ready"
  ↓
Wake Word: 🤩 Excited → "👂 Listening..."
  ↓
Recording: 🤩 Excited → "👂 I'm listening! What can I help you with?"
  ↓
Processing: 🤔 Thoughtful → "🤔 Let me think about that..."
  ↓
Speaking: 😊 Happy → "💬 Speaking..."
  ↓
Idle: 😊 Happy → "😊 Ready for your next question"
```

## Customization

You can customize emotions in `misbil_bot/modules/ui_display.py`:

```python
self._emotion_map = {
    'idle': 'happy',
    'listening': 'excited',  # Change to 'wink' for playful
    'thinking': 'thoughtful',
    'speaking': 'happy',
    'error': 'sad'
}
```

## Future Enhancements

- Random emotion variations
- Emotion transitions
- Context-aware emotions (happy responses, concerned errors)
- User preference-based emotions

