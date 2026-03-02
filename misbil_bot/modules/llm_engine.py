"""
LLM Engine Module - OpenAI API integration for fast, high-quality responses.
"""

import asyncio
import logging
from typing import Optional, List, Dict, Any

try:
    from openai import AsyncOpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("OpenAI not available. Install with: pip install openai")

from misbil_bot.modules.base import BaseModule

logger = logging.getLogger(__name__)


class LLMEngine(BaseModule):
    """LLM engine using OpenAI API."""
    
    def __init__(self, config: dict, event_bus):
        """Initialize LLM engine.
        
        Config options:
            api_key: OpenAI API key (required)
            model: Model to use (default: gpt-4o-mini)
            temperature: Sampling temperature (default: 0.7)
            max_tokens: Maximum tokens in response (default: 256)
            system_prompt: System prompt for the assistant
        """
        super().__init__(config, event_bus)
        self.api_key = config.get('api_key') or config.get('openai_api_key')
        self.model = config.get('model', 'gpt-4o-mini')
        self.temperature = config.get('temperature', 0.7)
        self.max_tokens = config.get('max_tokens', 100)  # Reduced for faster, more concise responses
        self.system_prompt = config.get(
            'system_prompt',
            """You are Misbil, a friendly and helpful AI assistant running on a Raspberry Pi.

Key guidelines:
- Be concise and conversational (1-2 sentences when possible)
- For questions about calendar, weather, time, or timers, acknowledge briefly then let plugins handle details
- Keep responses natural and friendly, like talking to a friend
- If asked about capabilities, mention: calendar, timers, general conversation
- Never make up information - if unsure, say so briefly"""
        )
        
        self.client = None
        self.conversation_history: List[Dict[str, str]] = []
        self.processing = False
    
    async def initialize(self):
        """Initialize OpenAI client."""
        if not OPENAI_AVAILABLE:
            logger.error("OpenAI not available. LLM will not work.")
            self.initialized = True
            return
        
        if not self.api_key:
            logger.error("OpenAI API key not provided. Set 'api_key' or 'openai_api_key' in config.")
            self.initialized = True
            return
        
        try:
            logger.info(f"Initializing OpenAI client with model: {self.model}")
            
            self.client = AsyncOpenAI(api_key=self.api_key)
            
            # Test connection with a simple request
            try:
                test_response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "system", "content": "Say 'OK' if you can hear me."}, 
                             {"role": "user", "content": "Test"}],
                    max_tokens=10
                )
                logger.info("✅ OpenAI connection test successful")
            except Exception as e:
                logger.warning(f"OpenAI connection test failed: {e}")
                # Continue anyway - might be a temporary issue
            
            logger.info("OpenAI client initialized")
            self.initialized = True
            
            # Subscribe to transcription events (but only process if no intent detected)
            self.event_bus.subscribe('general_conversation', self._on_general_conversation)
            logger.info("✅ LLM engine subscribed to 'general_conversation' events")
            
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI: {e}", exc_info=True)
            raise
    
    async def _on_general_conversation(self, event_data: dict):
        """Process general conversation (no specific intent detected)."""
        logger.info("📥 LLM engine received 'general_conversation' event")
        
        if self.processing:
            logger.warning("⚠️ LLM already processing, skipping this request")
            return
        
        if not self.client:
            logger.error("❌ OpenAI client not available!")
            return
        
        user_text = event_data.get('text', '').strip()
        
        # Skip if empty
        if not user_text:
            logger.warning("⚠️ Empty user text, skipping")
            return
        
        self.processing = True
        
        logger.info(f"🤔 Processing with OpenAI: '{user_text}'")
        
        try:
            import time
            start_time = time.time()
            
            # Build messages from conversation history
            messages = [{"role": "system", "content": self.system_prompt}]
            
            # Add conversation history (last 4 messages = 2 exchanges for context)
            # Keep it short for faster responses
            for msg in self.conversation_history[-4:]:
                messages.append({
                    "role": msg['role'],
                    "content": msg['content']
                })
            
            # Add current user message
            messages.append({"role": "user", "content": user_text})
            
            logger.info(f"📡 Calling OpenAI API (model: {self.model}, messages: {len(messages)})...")
            
            # Call OpenAI API with timeout and optimized settings
            try:
                response = await asyncio.wait_for(
                    self.client.chat.completions.create(
                        model=self.model,
                        messages=messages,
                        temperature=self.temperature,
                        max_tokens=self.max_tokens,
                        stream=False
                    ),
                    timeout=20.0  # 20 second total timeout
                )
            except asyncio.TimeoutError:
                logger.error("⏱️ OpenAI API timeout (>20s)")
                raise Exception("OpenAI API request timed out")
            
            elapsed = time.time() - start_time
            logger.info(f"✅ OpenAI response received in {elapsed:.2f} seconds")
            
            # Extract response text
            if response.choices and len(response.choices) > 0:
                response_text = response.choices[0].message.content.strip()
            else:
                response_text = "I'm sorry, I didn't get a response. Could you try again?"
            
            if not response_text:
                logger.warning("⚠️ OpenAI returned empty response")
                response_text = "I'm sorry, I didn't understand that. Could you rephrase?"
            
            # Update conversation history
            self.conversation_history.append({'role': 'user', 'content': user_text})
            self.conversation_history.append({'role': 'assistant', 'content': response_text})
            
            # Keep history manageable (last 6 messages = 3 exchanges)
            # Shorter history = faster API calls
            if len(self.conversation_history) > 6:
                self.conversation_history = self.conversation_history[-6:]
            
            # Make the bot's response very visible
            logger.info("")
            logger.info("=" * 60)
            logger.info(f"🤖 MISBIL'S ANSWER: {response_text}")
            logger.info("=" * 60)
            logger.info("")
            
            # Publish response immediately
            self.event_bus.publish('llm_response_ready', {
                'response': response_text,
                'user_input': user_text
            })
            logger.info("✅ Response published to event bus")
            
        except Exception as e:
            logger.error(f"❌ OpenAI API error: {e}", exc_info=True)
            error_msg = "I'm sorry, I encountered an error. Please try again."
            logger.info(f"📢 Sending error message: {error_msg}")
            self.event_bus.publish('llm_response_ready', {
                'response': error_msg,
                'user_input': user_text
            })
            self.event_bus.publish('error', {
                'module': 'llm',
                'error': str(e)
            })
        finally:
            self.processing = False
            logger.debug("LLM processing flag reset")
    
    async def shutdown(self):
        """Shutdown LLM engine."""
        await super().shutdown()
        self.client = None
        self.conversation_history = []
