"""
Intent Recognition Module - Extracts user intents from transcribed text.

Uses regex patterns for common commands and LLM for complex intents.
Inspired by Viam reference code but implemented independently.
"""

import re
import logging
from typing import Dict, Any, Optional, List

from misbil_bot.modules.base import BaseModule

logger = logging.getLogger(__name__)


# Common intent patterns (regex-based for fast matching)
INTENT_PATTERNS = [
    {
        "name": "set_timer",
        # e.g. "set the timer for 5 minutes", "start a timer for 10 secs"
        "pattern": r"(?:set|start) (?:the )?(?:a )?timer for (\d+(?:-\d+)?) (?:minutes?|seconds?|mins?|secs?)",
        "params": ["duration", "unit"]
    },
    {
        "name": "set_timer",
        # e.g. "set it for 5 minutes", "start it for 30 seconds"
        "pattern": r"(?:set|start) (?:the )?(?:it|timer) for (\d+(?:-\d+)?) (?:minutes?|seconds?|mins?|secs?)",
        "params": ["duration", "unit"]
    },
    {
        "name": "set_timer",
        # e.g. "start a 5 minute timer", "set a 10 second timer"
        "pattern": r"(?:set|start|begin) (?:the )?(?:a )?(\d+(?:-\d+)?) (?:minutes?|seconds?|mins?|secs?) timer",
        "params": ["duration", "unit"]
    },
    {
        "name": "set_pomodoro",
        "pattern": r"(?:start|begin) (?:pomodoro|pomodoro timer) for (\d+) minutes?",
        "params": ["duration"]
    },
    {
        "name": "show_calendar",
        "pattern": r"(?:show|display|list|what'?s? on) (?:my )?(?:calendar|events|meetings|schedule)",
        "params": []
    },
    {
        "name": "check_calendar",
        "pattern": r"(?:check|what'?s? on) (?:my )?(?:calendar|schedule)",
        "params": []
    },
    {
        "name": "next_event",
        "pattern": r"(?:what'?s?|tell me) (?:my )?(?:next|upcoming) (?:event|meeting|appointment)",
        "params": []
    },
    {
        "name": "dismiss",
        "pattern": r"(?:dismiss|close|cancel) (?:notification|window|alert)",
        "params": []
    },
    {
        "name": "set_alarm",
        "pattern": r"(?:set|schedule) an? alarm for (\d{1,2}):(\d{2})",
        "params": ["hour", "minute"]
    },
    {
        "name": "what_time",
        # e.g. "what is the time", "what's the time", "tell me the time"
        "pattern": r"(?:what(?:'s| is)?|tell me) (?:the )?time",
        "params": []
    },
    {
        "name": "what_date",
        # e.g. "what is today's date", "what's the date today", "tell me the date"
        "pattern": r"(?:what(?:'s| is)?|tell me) (?:today'?s )?(?:the )?date",
        "params": []
    },
    {
        "name": "weather_query",
        "pattern": r"(?:what(?:'s| is)?|how is|how's) (?:the )?weather in ([a-zA-Z\\s]+)",
        "params": ["location"]
    },
    {
        "name": "capabilities_help",
        # e.g. "what can you do", "help", "show commands"
        "pattern": r"(?:what can you do|help|show (?:me )?(?:what you can do|commands|abilities))",
        "params": []
    },
    {
        "name": "ui_mode_home",
        "pattern": r"(?:go|back|exit) (?:to )?(?:home|home screen)|home mode|exit",
        "params": []
    },
    {
        "name": "ui_mode_clock",
        "pattern": r"(?:switch|go|start) (?:to )?(?:clock|clock mode)|(?:open|start) clock",
        "params": []
    },
    {
        "name": "ui_mode_timer",
        "pattern": r"(?:switch|go) to (?:timer|timer mode)|open timer",
        "params": []
    },
    {
        "name": "ui_mode_ai",
        "pattern": r"(?:switch|go) to (?:ai|chat|assistant)(?: mode)?|open chat",
        "params": []
    },
    {
        "name": "stop",
        # General stop (music, timers, etc.)
        "pattern": r"(?:stop|cancel|abort)",
        "params": []
    },
    {
        "name": "stop",
        # Explicit timer stop: "stop the timer", "exit timer", "exit from timer"
        "pattern": r"(?:stop|cancel|exit)(?: the)? timer",
        "params": []
    },
]


class IntentRecognitionModule(BaseModule):
    """Intent recognition module using regex and LLM."""
    
    def __init__(self, config: dict, event_bus):
        """Initialize intent recognition module.
        
        Config options:
            use_llm: Use LLM for intent extraction (default: True)
            patterns: Additional custom patterns (optional)
        """
        super().__init__(config, event_bus)
        self.use_llm = config.get('use_llm', True)
        self.custom_patterns = config.get('patterns', [])
        self.all_patterns = INTENT_PATTERNS + self.custom_patterns
    
    async def initialize(self):
        """Initialize intent recognition."""
        # Subscribe to transcription events
        self.event_bus.subscribe('transcription_complete', self._on_transcription)
        self.initialized = True
        logger.info("Intent recognition module initialized")
    
    async def _on_transcription(self, event_data: dict):
        """Process transcription and extract intent."""
        text = event_data.get('text', '').strip()
        if not text:
            return
        
        logger.info(f"Extracting intent from: {text}")
        text_lower = text.lower()

        # 1) Keyword-based routing for core commands (never call OpenAI for these)
        # Timer-related speech
        if any(word in text_lower for word in ["timer", "countdown", "pomodoro"]):
            intent = self._extract_intent_regex(text) or {
                "name": "set_timer",
                "params": {},
                "method": "keyword",
                "original_text": text,
            }
        # Calendar-related speech
        elif any(word in text_lower for word in ["calendar", "schedule", "meeting", "meetings", "events"]):
            intent = self._extract_intent_regex(text) or {
                "name": "show_calendar",
                "params": {},
                "method": "keyword",
                "original_text": text,
            }
        # Help / capabilities
        elif any(phrase in text_lower for phrase in ["what can you do", "help", "show commands"]):
            intent = {
                "name": "capabilities_help",
                "params": {},
                "method": "keyword",
                "original_text": text,
            }
        else:
            # 2) Fallback to regex/heuristics for other intents (time, date, stop, weather, etc.)
            intent = self._extract_intent_regex(text)
        
        if intent:
            logger.info(f"✅ Intent detected: {intent.get('name')} (regex)")
            self.event_bus.publish('intent_detected', {
                'intent': intent,
                'original_text': text,
                'confidence': 'high'
            })
        else:
            # No intent detected, pass to OpenAI for general conversation
            logger.info("No specific intent detected, passing to OpenAI for general conversation")
            logger.info(f"📤 Publishing 'general_conversation' event with text: {text[:50]}...")
            self.event_bus.publish('general_conversation', {
                'text': text
            })
            logger.info("✅ Event published successfully")
    
    def _extract_intent_regex(self, text: str) -> Optional[Dict[str, Any]]:
        """Extract intent using regex patterns.
        
        Args:
            text: Input text
            
        Returns:
            Intent dictionary or None
        """
        text_lower = text.lower()
        
        for pattern_def in self.all_patterns:
            pattern = pattern_def['pattern']
            match = re.search(pattern, text_lower, re.IGNORECASE)
            
            if match:
                params = {}
                param_names = pattern_def.get('params', [])
                groups = match.groups()
                full_match = match.group(0).lower()
                
                # Map matched groups to parameter names
                for i, param_name in enumerate(param_names):
                    if i < len(groups):
                        params[param_name] = groups[i]
                
                # For timer intents, extract unit from the matched text
                if pattern_def['name'] == 'set_timer' and 'unit' in param_names and 'unit' not in params:
                    if 'second' in full_match or 'sec' in full_match:
                        params['unit'] = 'seconds'
                    else:
                        params['unit'] = 'minutes'
                
                return {
                    'name': pattern_def['name'],
                    'params': params,
                    'method': 'regex',
                    'original_text': text
                }
        
        # Heuristic fallback: if user mentions "timer" plus a number, treat as set_timer
        if "timer" in text_lower:
            # Look for any digit sequence like "5" or "10"
            generic_match = re.search(r"(\d+)", text_lower)
            if generic_match:
                duration = generic_match.group(1)
                if "second" in text_lower or "sec" in text_lower:
                    unit = "seconds"
                else:
                    unit = "minutes"
                
                return {
                    "name": "set_timer",
                    "params": {"duration": duration, "unit": unit},
                    "method": "heuristic",
                    "original_text": text,
                }

        # Heuristic fallback: if user mentions calendar/schedule/meetings, treat as show_calendar
        if any(word in text_lower for word in ["calendar", "schedule", "meetings", "events"]):
            return {
                "name": "show_calendar",
                "params": {},
                "method": "heuristic",
                "original_text": text,
            }
        
        # Heuristic fallback: if user says "start clock" or mentions clock mode
        if "clock" in text_lower and ("start" in text_lower or "open" in text_lower or "go" in text_lower or "switch" in text_lower):
            return {
                "name": "ui_mode_clock",
                "params": {},
                "method": "heuristic",
                "original_text": text,
            }
        
        # Heuristic fallback: if user says "exit" or "go home" or "back home"
        if any(word in text_lower for word in ["exit", "go home", "back home", "home screen"]):
            return {
                "name": "ui_mode_home",
                "params": {},
                "method": "heuristic",
                "original_text": text,
            }
        
        return None
    
    async def _extract_intent_llm(self, text: str) -> Optional[Dict[str, Any]]:
        """Extract intent using LLM.
        
        Args:
            text: Input text
            
        Returns:
            Intent dictionary or None
        """
        # Wait for LLM response via event
        # This is a simplified approach - in practice, you'd call LLM directly
        # or use the event bus to request LLM processing
        
        prompt = f"""Extract the intent from this user command: "{text}"

Return the intent in this format: intent_name(param1, param2, ...)

Available intents:
- set_timer(duration, unit)
- set_pomodoro(duration)
- show_calendar()
- dismiss()
- set_alarm(hour, minute)
- what_time()
- what_date()
- stop()

If no specific intent matches, return: general_conversation()

Intent:"""
        
        # Publish request for LLM processing
        # The LLM module will process this and publish response
        # For now, we'll use a simple pattern match on LLM response
        
        # This would be handled by the LLM engine module
        # We'll subscribe to LLM responses and parse them
        
        return None  # Placeholder - would be implemented with LLM integration
    
    def register_pattern(self, name: str, pattern: str, params: List[str] = None):
        """Register a custom intent pattern.
        
        Args:
            name: Intent name
            pattern: Regex pattern
            params: Parameter names (matched groups)
        """
        if params is None:
            params = []
        
        self.all_patterns.append({
            'name': name,
            'pattern': pattern,
            'params': params
        })
        
        logger.info(f"Registered custom intent pattern: {name}")
    
    async def shutdown(self):
        """Shutdown intent recognition."""
        await super().shutdown()

