# Conversation Flow

## Overview

Misbil Bot now has a smooth, natural conversation flow with proper state management and animations.

## Complete Flow

### 1. **Idle State** (Waiting)
- **Animation**: `blink.mp4` (Happy emotion)
- **Status**: "😊 Ready"
- **Message**: "😊 Ready! Say 'Hey Misbil' for your next question"
- **Wake Word**: Continuously listening for "Hey Misbil"

### 2. **Wake Word Detected** → Listening
- **Animation**: `yellow.mp4` (Excited emotion) ✨
- **Status**: "👂 Listening..."
- **Message**: "👂 I'm listening! What can I help you with?"
- **Action**: Bot starts recording (5 seconds)
- **State**: `processing = True` (prevents new wake words)

### 3. **Recording Your Question**
- **Animation**: `yellow.mp4` (Excited emotion)
- **Status**: "👂 Listening..."
- **Action**: Audio is being captured

### 4. **Processing Transcription**
- **Animation**: (Thoughtful emotion)
- **Status**: "🤔 Thinking..."
- **Message**: "🤔 Let me think about that..."
- **Action**: Whisper converts speech to text

### 5. **Empty Transcription** (If no speech detected)
- **Animation**: Returns to `blink.mp4` (Happy)
- **Status**: "😊 Ready"
- **Message**: "😊 Say 'Hey Misbil' to try again"
- **State**: `processing = False` (ready for next wake word)

### 6. **LLM Processing**
- **Animation**: (Thoughtful emotion)
- **Status**: "🤔 Thinking..."
- **Message**: "🤔 Let me think about that..."
- **Action**: LLM generates response (5-15 seconds)

### 7. **Speaking Response**
- **Animation**: `speaking.mp4` (Happy emotion)
- **Status**: "💬 Speaking..."
- **Message**: "💬 Speaking..."
- **Action**: TTS converts text to speech and plays audio

### 8. **Response Complete** → Back to Idle
- **Animation**: `blink.mp4` (Happy emotion)
- **Status**: "😊 Ready"
- **Message**: "😊 Ready! Say 'Hey Misbil' for your next question"
- **State**: `processing = False` (ready for next wake word)
- **Wake Word**: Ready to detect next "Hey Misbil"

## State Management

### Processing Flag
- `processing = True`: Bot is handling a conversation (wake word → answer)
- `processing = False`: Bot is idle and ready for next wake word
- Prevents overlapping conversations
- Automatically resets after TTS completes or on error

### Error Handling
- If error occurs: Shows sad emotion, then returns to idle after 2 seconds
- Processing flag is reset
- Bot is ready for next interaction

## Animation Mapping

| State | Animation | Emotion |
|-------|-----------|---------|
| Idle | `blink.mp4` | Happy |
| Listening | `yellow.mp4` | Excited |
| Thinking | (Thoughtful) | Thoughtful |
| Speaking | `speaking.mp4` | Happy |
| Error | `red.mp4` | Sad |

## Smooth Transitions

1. **No Overlapping**: Processing flag prevents new wake words during conversation
2. **Proper Delays**: Brief pauses for natural flow
3. **Clear Messages**: UI shows exactly what's happening
4. **Error Recovery**: Errors reset state and return to idle
5. **Empty Handling**: Empty transcriptions handled gracefully

## Example Conversation

```
User: "Hey Misbil"
Bot: [yellow.mp4 plays] "👂 I'm listening! What can I help you with?"
User: "What is the weather?"
Bot: [thoughtful animation] "🤔 Let me think about that..."
Bot: [speaking.mp4 plays] "💬 Speaking..." [speaks answer]
Bot: [blink.mp4 plays] "😊 Ready! Say 'Hey Misbil' for your next question"

[Bot waits for next "Hey Misbil"]
```

## Key Features

✅ **Continuous Listening**: Wake word always active (except during processing)
✅ **State Protection**: Can't start new conversation while processing
✅ **Smooth Animations**: Videos play at appropriate times
✅ **Clear Feedback**: UI shows current state clearly
✅ **Error Recovery**: Errors don't break the flow
✅ **Natural Flow**: Brief pauses for natural conversation rhythm

