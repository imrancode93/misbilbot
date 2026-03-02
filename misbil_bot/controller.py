"""
System Controller - Main orchestrator for Misbil Bot.

Manages module lifecycle, event bus, and system state.
"""

import asyncio
import logging
from typing import Dict, Any

from misbil_bot.event_bus import EventBus
from misbil_bot.modules.audio_input import AudioInputModule
from misbil_bot.modules.wake_word import WakeWordModule
from misbil_bot.modules.speech_to_text import STTModule
from misbil_bot.modules.intent_recognition import IntentRecognitionModule
from misbil_bot.modules.llm_engine import LLMEngine
from misbil_bot.modules.text_to_speech import TTSModule
from misbil_bot.modules.ui_display import UIDisplayModule

logger = logging.getLogger(__name__)


class SystemController:
    """Main system controller."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize system controller.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.event_bus = EventBus()
        self.modules = {}
        self.plugins = {}   # Always define plugins so shutdown works even if initialize() fails early
        self.running = False
        self.processing = False  # Track if we're processing a conversation
        
    async def initialize(self):
        """Initialize all modules in optimized order."""
        logger.info("Initializing modules...")
        
        # Start event bus first (needed for all subscriptions)
        await self.event_bus.start()
        
        # Initialize modules in optimized order (critical first, heavy models last)
        # 1. Audio input (needed for wake word)
        self.modules['audio_input'] = AudioInputModule(
            self.config.get('audio_input', {}),
            self.event_bus
        )
        await self.modules['audio_input'].initialize()
        logger.info("✅ Module 'audio_input' initialized")
        
        # 2. Wake word (needed to start listening)
        self.modules['wake_word'] = WakeWordModule(
            self.config.get('wake_word', {}),
            self.event_bus
        )
        await self.modules['wake_word'].initialize()
        logger.info("✅ Module 'wake_word' initialized")
        
        # 3. UI (show status while loading heavy models)
        self.modules['ui'] = UIDisplayModule(
            self.config.get('ui', {}),
            self.event_bus
        )
        await self.modules['ui'].initialize()
        logger.info("✅ Module 'ui' initialized")
        
        # 4. Intent recognition (lightweight, no models)
        self.modules['intent'] = IntentRecognitionModule(
            self.config.get('intent', {}),
            self.event_bus
        )
        await self.modules['intent'].initialize()
        logger.info("✅ Module 'intent' initialized")
        
        # 5. LLM (OpenAI - fast, no local model loading)
        self.modules['llm'] = LLMEngine(
            self.config.get('llm', {}),
            self.event_bus
        )
        await self.modules['llm'].initialize()
        logger.info("✅ Module 'llm' initialized")
        
        # 6. STT (Whisper - heavy model, load in background)
        logger.info("Loading STT model (this may take a moment)...")
        self.modules['stt'] = STTModule(
            self.config.get('stt', {}),
            self.event_bus
        )
        # Load STT in background task so bot can start listening
        asyncio.create_task(self._load_stt_background())
        
        # 7. TTS (Piper - can load in background)
        self.modules['tts'] = TTSModule(
            self.config.get('tts', {}),
            self.event_bus
        )
        asyncio.create_task(self._load_tts_background())
        
        # Load and initialize plugins (after core modules)
        self.plugins = {}
        await self._load_plugins()
        
        # Setup event subscriptions
        self._setup_event_handlers()
        
        logger.info("✅ Core modules initialized - bot ready to listen!")
        logger.info("   (STT and TTS models loading in background)")
    
    async def _load_stt_background(self):
        """Load STT model in background."""
        try:
            await self.modules['stt'].initialize()
            logger.info("✅ Module 'stt' initialized (background)")
        except Exception as e:
            logger.error(f"Failed to initialize STT: {e}", exc_info=True)
    
    async def _load_tts_background(self):
        """Load TTS model in background."""
        try:
            await self.modules['tts'].initialize()
            logger.info("✅ Module 'tts' initialized (background)")
        except Exception as e:
            logger.warning(f"TTS initialization failed (will use fallback): {e}")
    
    async def _load_plugins(self):
        """Load and initialize plugins from config."""
        plugins_config = self.config.get('plugins', {})
        enabled_plugins = plugins_config.get('enabled', [])
        
        if not enabled_plugins:
            logger.info("No plugins enabled")
            return
        
        logger.info(f"Loading {len(enabled_plugins)} plugins...")
        
        # Import plugin classes
        plugin_classes = {
            'calendar': None,
            'timer': None,
        }
        
        try:
            from misbil_bot.plugins.calendar import CalendarPlugin
            plugin_classes['calendar'] = CalendarPlugin
        except ImportError as e:
            logger.warning(f"Could not import CalendarPlugin: {e}")
        
        try:
            from misbil_bot.plugins.timer import TimerPlugin
            plugin_classes['timer'] = TimerPlugin
        except ImportError as e:
            logger.warning(f"Could not import TimerPlugin: {e}")
        
        # Initialize enabled plugins
        for plugin_name in enabled_plugins:
            plugin_class = plugin_classes.get(plugin_name)
            if not plugin_class:
                logger.warning(f"Plugin '{plugin_name}' not found, skipping")
                continue
            
            try:
                # Get plugin-specific config
                plugin_config = plugins_config.get(plugin_name, {})
                
                # Merge with cloud config if available
                cloud_config = self.config.get('cloud', {})
                if plugin_name == 'calendar' and cloud_config.get('enabled'):
                    gcp_config = cloud_config.get('gcp', {})
                    if 'credentials_path' not in plugin_config:
                        plugin_config['credentials_path'] = gcp_config.get('credentials_path', 'credentials.json')
                    if 'project_id' not in plugin_config:
                        plugin_config['project_id'] = gcp_config.get('project_id')
                
                plugin = plugin_class(plugin_config, self.event_bus)
                await plugin.initialize()
                self.plugins[plugin_name] = plugin
                logger.info(f"✅ Plugin '{plugin_name}' initialized")
            except Exception as e:
                logger.error(f"Failed to initialize plugin '{plugin_name}': {e}", exc_info=True)
                # Don't raise - continue with other plugins
    
    def _setup_event_handlers(self):
        """Setup system-level event handlers."""
        # Handle wake word detection
        self.event_bus.subscribe('wake_word_detected', self._on_wake_word)
        
        # Handle transcription
        self.event_bus.subscribe('transcription_complete', self._on_transcription)
        
        # Handle intent detection (for immediate command execution)
        self.event_bus.subscribe('intent_detected', self._on_intent_detected)
        
        # Handle LLM response (for general conversation)
        self.event_bus.subscribe('llm_response_ready', self._on_llm_response)
        
        # Handle TTS complete
        self.event_bus.subscribe('tts_complete', self._on_tts_complete)
        
        # Handle timer events
        self.event_bus.subscribe('timer_started', self._on_timer_started)
        self.event_bus.subscribe('timer_update', self._on_timer_update)
        self.event_bus.subscribe('timer_finished', self._on_timer_finished)

        # Handle UI touch events
        self.event_bus.subscribe('ui_mode_selected', self._on_ui_mode_selected)
        self.event_bus.subscribe('ui_stop_timer', self._on_ui_stop_timer)
        
        # Handle errors
        self.event_bus.subscribe('error', self._on_error)
    
    async def _on_wake_word(self, event_data: Dict[str, Any]):
        """Handle wake word detection."""
        # Ignore wake word if we're already processing
        if self.processing:
            logger.debug("Already processing a conversation, ignoring wake word")
            return
        
        # Mark as processing
        self.processing = True
        
        # Switch into AI mode when wake word is detected
        try:
            await self.modules['ui'].set_mode("ai")
        except Exception:
            pass

        # Show excited emotion when wake word detected
        await self.modules['ui'].update_status("listening", "excited")
        await self.modules['ui'].update_message("👂 I'm listening! What can I help you with?")

        # Also speak a short greeting so the user knows the bot is ready.
        # This uses the same TTS path as normal answers.
        try:
            self.event_bus.publish('llm_response_ready', {
                'response': "Hey, I'm listening. What can I help you with?"
            })
        except Exception as e:
            logger.warning(f"Failed to publish wake-word greeting: {e}")

        # STT module will automatically start recording
    
    async def _on_transcription(self, event_data: Dict[str, Any]):
        """Handle transcription completion."""
        text = event_data.get('text', '').strip()
        
        # Handle empty transcription (user didn't say anything)
        if not text:
            logger.info("⚠️ No speech detected after wake word - returning to idle")
            await asyncio.sleep(0.5)  # Brief pause
            await self.modules['ui'].update_status("idle", "happy")
            await self.modules['ui'].update_message("😊 Say 'Hey Misbil' to try again")
            self.processing = False  # Reset processing flag
            return
        
        # Intent recognition module will process the text and either:
        # 1. Detect an intent -> publish 'intent_detected' (handled immediately)
        # 2. No intent -> publish 'general_conversation' (handled by LLM)
        # So we just wait for one of those events
        logger.info(f"📝 Transcription: {text}")
        await self.modules['ui'].update_status("thinking", "thoughtful")
        await self.modules['ui'].update_message("🤔 Processing...")
    
    async def _on_intent_detected(self, event_data: Dict[str, Any]):
        """Handle intent detection - commands are handled immediately by plugins."""
        intent = event_data.get('intent', {})
        intent_name = intent.get('name')
        
        logger.info(f"✅ Intent detected: {intent_name}")

        # Special handling for certain built-in intents (without a separate plugin)
        if intent_name == 'weather_query':
            params = intent.get('params', {})
            location = (params.get('location') or 'your area').strip().rstrip('.')
            # Simple, honest response – no live weather API yet.
            response = (
                f"I can't check live weather yet, but you can quickly see the current weather in {location} "
                "using your favorite weather app or website."
            )
            # Update UI and trigger TTS via the normal LLM response path
            self.event_bus.publish('llm_response_ready', {'response': response})
            await self.modules['ui'].update_status("speaking", "happy")
            await self.modules['ui'].update_message(f"💬 {response}")
            return
        elif intent_name == 'capabilities_help':
            # Simple, honest list of what Misbil can do today.
            response = (
                "I can do a few things for you right now: "
                "wake on 'Hey Misbil' and chat using OpenAI, "
                "set and stop timers, "
                "read your upcoming Google Calendar events like today or your next meeting, "
                "and answer simple questions like the date or time. "
                "Bluetooth audio is also set up so I speak through your JBL speaker."
            )
            self.event_bus.publish('llm_response_ready', {'response': response})
            await self.modules['ui'].update_status("speaking", "happy")
            await self.modules['ui'].update_message("💬 What I can do: timers, calendar, and chat.")
            return
        elif intent_name == 'what_time':
            from datetime import datetime
            now = datetime.now()
            spoken = now.strftime("It's %I:%M %p")
            self.event_bus.publish('llm_response_ready', {'response': spoken})
            await self.modules['ui'].update_status("speaking", "happy")
            await self.modules['ui'].update_message(f"⏰ {spoken}")
            return
        elif intent_name == 'what_date':
            from datetime import datetime
            today = datetime.now().strftime("%A, %B %d, %Y")
            spoken = f"Today is {today}"
            self.event_bus.publish('llm_response_ready', {'response': spoken})
            await self.modules['ui'].update_status("speaking", "happy")
            await self.modules['ui'].update_message(f"📅 {spoken}")
            return
        elif intent_name in ('ui_mode_home', 'ui_mode_clock', 'ui_mode_timer', 'ui_mode_ai'):
            mode_map = {
                'ui_mode_home': 'home',
                'ui_mode_clock': 'clock',
                'ui_mode_timer': 'timer',
                'ui_mode_ai': 'ai',
            }
            mode = mode_map[intent_name]
            try:
                await self.modules['ui'].set_mode(mode)
                # Update UI status
                if mode == 'clock':
                    await self.modules['ui'].update_status("idle", "happy")
                    await self.modules['ui'].update_message("🕒 Clock Mode")
                elif mode == 'home':
                    await self.modules['ui'].update_status("idle", "happy")
                    await self.modules['ui'].update_message("🏠 Home")
                elif mode == 'timer':
                    await self.modules['ui'].update_status("idle", "happy")
                    await self.modules['ui'].update_message("⏱️ Timer Mode")
                elif mode == 'ai':
                    await self.modules['ui'].update_status("idle", "happy")
                    await self.modules['ui'].update_message("🤖 AI Chat Mode")
            except Exception as e:
                logger.error(f"Failed to switch to {mode} mode: {e}")
            # Spoken confirmation
            if mode == 'home':
                self.event_bus.publish('llm_response_ready', {'response': "Returning to home screen."})
            else:
                self.event_bus.publish('llm_response_ready', {'response': f"Switching to {mode} mode."})
            return
        
        # Intent will be handled by the appropriate plugin (calendar, timer, etc.)
        # They will publish their own responses via 'llm_response_ready' or directly update UI
        # For now, we just acknowledge that we're processing the intent
        await self.modules['ui'].update_status("thinking", "thoughtful")
        await self.modules['ui'].update_message(f"🔧 Executing: {intent_name}...")
    
    async def _on_llm_response(self, event_data: Dict[str, Any]):
        """Handle LLM response."""
        response = event_data.get('response', '')
        await self.modules['ui'].update_status("speaking", "happy")
        # Show a preview of the response on the UI so the user can read it
        if response:
            preview = response if len(response) <= 160 else response[:157] + "..."
            await self.modules['ui'].update_message(f"💬 {preview}")
        else:
            await self.modules['ui'].update_message("💬 Speaking...")
        # TTS will convert to speech
    
    async def _on_tts_complete(self, event_data: Dict[str, Any]):
        """Handle TTS completion - return to idle and wait for next wake word."""
        logger.debug("TTS complete, returning to idle")
        
        # Brief pause to let the last word sink in
        await asyncio.sleep(0.3)
        
        # Return to idle state - ready for next interaction
        await self.modules['ui'].update_status("idle", "happy")
        await self.modules['ui'].update_message("😊 Ready! Say 'Hey Misbil' for your next question")
        
        # Reset processing flag - ready for next conversation
        self.processing = False
        
        # Wake word module is already listening, no action needed
        logger.debug("✅ Ready for next wake word")
    
    async def _on_error(self, event_data: Dict[str, Any]):
        """Handle errors."""
        error = event_data.get('error', 'Unknown error')
        module = event_data.get('module', 'unknown')
        logger.error(f"Error in module '{module}': {error}")
        
        # Show error state briefly, then return to idle
        await self.modules['ui'].update_status("error", "sad")
        await self.modules['ui'].update_message("😟 Something went wrong. Say 'Hey Misbil' to try again")
        
        # After a moment, return to idle
        await asyncio.sleep(2.0)
        await self.modules['ui'].update_status("idle", "happy")
        await self.modules['ui'].update_message("😊 Ready! Say 'Hey Misbil' to start")
        
        # Reset processing flag on error
        self.processing = False
    
    async def _on_timer_started(self, event_data: Dict[str, Any]):
        """Handle timer started event."""
        timer_id = event_data.get('timer_id', 'unknown')
        duration = event_data.get('duration', 0)
        duration_text = event_data.get('duration_text', f"{duration} seconds")
        
        logger.info(f"⏱️ Timer '{timer_id}' started: {duration_text}")
        # Auto-switch UI to timer mode when a timer starts
        try:
            await self.modules['ui'].set_mode("timer")
            # Wait a moment for mode switch to complete
            await asyncio.sleep(0.1)
        except Exception as e:
            logger.error(f"Failed to switch to timer mode: {e}")
        
        # Format initial countdown display
        minutes = duration // 60
        seconds = duration % 60
        if minutes > 0:
            initial_countdown = f"⏱️ {minutes:02d}:{seconds:02d}"
        else:
            initial_countdown = f"⏱️ {seconds}s"
        
        # Update immediately with countdown format
        await self.modules['ui'].update_message(initial_countdown)
        logger.info(f"⏱️ Sent initial countdown: {initial_countdown}")
        
        # Also drive a simple UI countdown ourselves so the timer is always visible,
        # even if timer_update events are delayed or missed.
        asyncio.create_task(self._run_timer_ui(timer_id, duration))
    
    async def _on_timer_update(self, event_data: Dict[str, Any]):
        """Handle timer update event - show countdown."""
        timer_id = event_data.get('timer_id', 'unknown')
        remaining = event_data.get('remaining', 0)
        minutes = event_data.get('minutes', 0)
        seconds = event_data.get('seconds', 0)
        
        # Format countdown nicely
        if minutes > 0:
            countdown_text = f"⏱️ {minutes:02d}:{seconds:02d}"
        else:
            countdown_text = f"⏱️ {seconds}s"
        
        logger.debug(f"⏱️ Timer update: {countdown_text} (remaining: {remaining}s)")
        await self.modules['ui'].update_message(countdown_text)
    
    async def _on_timer_finished(self, event_data: Dict[str, Any]):
        """Handle timer finished event."""
        timer_id = event_data.get('timer_id', 'unknown')
        logger.info(f"⏱️ Timer '{timer_id}' finished!")
        await self.modules['ui'].update_status("speaking", "excited")
        await self.modules['ui'].update_message("⏱️ Timer finished!")
        # Timer plugin will handle TTS notification
        
        # Wait a few seconds for user to see/hear the completion message, then return to home
        await asyncio.sleep(3.0)  # 3 seconds to see "Timer finished!" message
        try:
            await self.modules['ui'].set_mode("home")
            logger.info("🏠 Returned to home screen after timer finished")
        except Exception as e:
            logger.error(f"Failed to return to home after timer: {e}")

    async def _on_ui_mode_selected(self, event_data: Dict[str, Any]):
        """User selected a UI mode from the touchscreen."""
        mode = (event_data.get("mode") or "home").lower()
        logger.info(f"🖥️ UI mode selected: {mode}")
        try:
            await self.modules['ui'].set_mode(mode)
        except Exception:
            pass
        # If user leaves AI mode, clear processing so wake word works again
        if mode != "ai":
            self.processing = False

    async def _on_ui_stop_timer(self, event_data: Dict[str, Any]):
        """Stop timer from touchscreen."""
        logger.info("🛑 UI requested timer stop")
        # Reuse existing stop intent path via timer plugin
        self.event_bus.publish("intent_detected", {"intent": {"name": "stop", "params": {}, "method": "ui"}})

    async def _run_timer_ui(self, timer_id: str, duration_seconds: int):
        """Local UI countdown, independent of plugin events."""
        remaining = max(int(duration_seconds), 0)
        logger.info(f"⏱️ Starting UI countdown loop for {duration_seconds}s")
        
        # First update immediately
        minutes = remaining // 60
        seconds = remaining % 60
        if minutes > 0:
            countdown_text = f"⏱️ {minutes:02d}:{seconds:02d}"
        else:
            countdown_text = f"⏱️ {seconds}s"
        await self.modules['ui'].update_message(countdown_text)
        logger.info(f"⏱️ Initial countdown: {countdown_text}")
        
        while remaining > 0:
            await asyncio.sleep(1)
            remaining -= 1
            
            # Check if timer was stopped
            if timer_id not in self.plugins.get('timer', {}).active_timers if hasattr(self.plugins.get('timer', {}), 'active_timers') else True:
                logger.info(f"⏱️ Timer stopped, exiting countdown loop")
                break
            
            minutes = remaining // 60
            seconds = remaining % 60
            if minutes > 0:
                countdown_text = f"⏱️ {minutes:02d}:{seconds:02d}"
            else:
                countdown_text = f"⏱️ {seconds}s"
            try:
                # Use direct update method for timer (bypasses async queue)
                if hasattr(self.modules['ui'], 'update_timer_direct'):
                    self.modules['ui'].update_timer_direct(countdown_text)
                else:
                    await self.modules['ui'].update_message(countdown_text)
                logger.info(f"⏱️ UI countdown: {countdown_text} ({remaining}s remaining)")
            except Exception as e:
                # Don't let UI errors kill the countdown
                logger.error(f"Failed to update timer UI: {e}", exc_info=True)
                break
        logger.info(f"⏱️ UI countdown finished")
    
    async def run(self):
        """Run the main event loop."""
        self.running = True
        logger.info("System controller running...")
        
        # Start all modules
        tasks = []
        logger.info("Starting all module tasks...")
        for name, module in self.modules.items():
            if hasattr(module, 'start'):
                logger.info(f"Creating task for module '{name}'...")
                task = asyncio.create_task(module.start())
                tasks.append((name, task))
                logger.info(f"✅ Task created for module '{name}'")
        
        # Start all plugins
        logger.info("Starting all plugins...")
        for name, plugin in self.plugins.items():
            if hasattr(plugin, 'start'):
                logger.info(f"Starting plugin '{name}'...")
                try:
                    await plugin.start()
                    logger.info(f"✅ Plugin '{name}' started")
                except Exception as e:
                    logger.error(f"Failed to start plugin '{name}': {e}")
        
        logger.info("=" * 60)
        logger.info("✅ MISBIL BOT READY")
        logger.info("   Say 'Hey Misbil' to start")
        logger.info("=" * 60)
        
        # Keep running until shutdown is requested
        try:
            loop_count = 0
            while self.running:
                loop_count += 1
                # Log every 60 seconds to show we're alive (quietly)
                if loop_count % 60 == 0:
                    logger.debug(f"Bot running... (waiting for wake word)")
                
                # Check if any task has completed or failed
                for name, task in tasks:
                    if task.done():
                        try:
                            result = await task  # This will raise if task had an exception
                            logger.error(f"❌ Module '{name}' task completed unexpectedly! Result: {result}")
                            logger.error(f"   This should not happen - module tasks should run indefinitely")
                        except Exception as e:
                            logger.error(f"❌ Module '{name}' task failed with exception: {e}", exc_info=True)
                            logger.error(f"   Stack trace above shows where the error occurred")
                
                # Sleep to prevent busy waiting
                await asyncio.sleep(1.0)
                
        except asyncio.CancelledError:
            logger.info("Tasks cancelled")
        except KeyboardInterrupt:
            logger.info("Interrupted by user")
            self.running = False
        finally:
            # Cancel all tasks
            for name, task in tasks:
                if not task.done():
                    task.cancel()
                    try:
                        await task
                    except asyncio.CancelledError:
                        pass
    
    async def shutdown(self):
        """Shutdown all modules and plugins."""
        logger.info("Shutting down modules...")
        self.running = False
        
        # Shutdown plugins first
        for name, plugin in self.plugins.items():
            try:
                if hasattr(plugin, 'shutdown'):
                    await plugin.shutdown()
                logger.info(f"Plugin '{name}' shut down")
            except Exception as e:
                logger.error(f"Error shutting down plugin '{name}': {e}")
        
        # Stop event bus
        await self.event_bus.stop()
        
        # Shutdown modules in reverse order
        for name in reversed(list(self.modules.keys())):
            try:
                module = self.modules[name]
                if hasattr(module, 'shutdown'):
                    await module.shutdown()
                logger.info(f"Module '{name}' shut down")
            except Exception as e:
                logger.error(f"Error shutting down module '{name}': {e}")
        
        logger.info("All modules shut down")

