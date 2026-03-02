"""
Timer Plugin - Pomodoro timer and general timer functionality.

Inspired by Viam reference code but implemented independently.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, Any

from misbil_bot.plugins.base import BasePlugin

logger = logging.getLogger(__name__)


class TimerPlugin(BasePlugin):
    """Timer plugin for pomodoro and general timers."""
    
    def __init__(self, config: dict, event_bus):
        """Initialize timer plugin.
        
        Config options:
            default_pomodoro_duration: Default pomodoro duration in minutes (default: 25)
        """
        super().__init__(config, event_bus)
        self.default_duration = config.get('default_pomodoro_duration', 25)
        self.active_timers = {}
        self.timer_tasks = {}
    
    async def initialize(self):
        """Initialize timer plugin."""
        # Subscribe to intent events
        self.event_bus.subscribe('intent_detected', self._on_intent)
        self.initialized = True
        logger.info("Timer plugin initialized")
    
    async def _on_intent(self, event_data: dict):
        """Handle timer-related intents."""
        intent = event_data.get('intent', {})
        intent_name = intent.get('name')
        params = intent.get('params', {})
        
        if intent_name == 'set_timer':
            duration_str = params.get('duration', '0')
            # Handle ranges like "4-5" by taking the first number
            if '-' in duration_str:
                duration_str = duration_str.split('-')[0]
            duration = int(duration_str)
            unit = params.get('unit', 'minutes').lower()
            
            # Convert to seconds
            if 'second' in unit or 'sec' in unit:
                duration_seconds = duration
            else:
                duration_seconds = duration * 60
            
            await self.start_timer('general', duration_seconds)
            
        elif intent_name == 'set_pomodoro':
            duration = int(params.get('duration', self.default_duration))
            await self.start_pomodoro(duration)
            
        elif intent_name == 'stop':
            await self.stop_all_timers()
    
    async def start_timer(self, timer_id: str, duration_seconds: int):
        """Start a timer.
        
        Args:
            timer_id: Unique timer identifier
            duration_seconds: Duration in seconds
        """
        if timer_id in self.active_timers:
            await self.stop_timer(timer_id)
        
        end_time = datetime.now() + timedelta(seconds=duration_seconds)
        self.active_timers[timer_id] = {
            'duration': duration_seconds,
            'end_time': end_time,
            'start_time': datetime.now()
        }
        
        logger.info(f"Timer '{timer_id}' started: {duration_seconds} seconds")
        
        # Format duration for display
        if duration_seconds >= 60:
            minutes = duration_seconds // 60
            seconds = duration_seconds % 60
            if seconds > 0:
                duration_text = f"{minutes} minute{'s' if minutes != 1 else ''} and {seconds} second{'s' if seconds != 1 else ''}"
            else:
                duration_text = f"{minutes} minute{'s' if minutes != 1 else ''}"
        else:
            duration_text = f"{duration_seconds} second{'s' if duration_seconds != 1 else ''}"
        
        # Publish timer started event
        self.event_bus.publish('timer_started', {
            'timer_id': timer_id,
            'duration': duration_seconds,
            'duration_text': duration_text
        })
        
        # Speak confirmation
        self.event_bus.publish('llm_response_ready', {
            'response': f"Timer set for {duration_text}. Starting now!"
        })
        
        # Start countdown task
        task = asyncio.create_task(self._countdown(timer_id, duration_seconds))
        self.timer_tasks[timer_id] = task
    
    async def start_pomodoro(self, duration_minutes: int):
        """Start a pomodoro timer.
        
        Args:
            duration_minutes: Duration in minutes
        """
        await self.start_timer('pomodoro', duration_minutes * 60)
        
        # Publish pomodoro-specific event
        self.event_bus.publish('pomodoro_started', {
            'duration': duration_minutes
        })
        
        # Notify user
        self.event_bus.publish('tts_request', {
            'text': f"Starting {duration_minutes} minute pomodoro timer"
        })
    
    async def _countdown(self, timer_id: str, duration_seconds: int):
        """Countdown task for timer.
        
        Args:
            timer_id: Timer identifier
            duration_seconds: Total duration
        """
        remaining = duration_seconds
        
        while remaining > 0 and timer_id in self.active_timers:
            # Publish timer update
            self.event_bus.publish('timer_update', {
                'timer_id': timer_id,
                'remaining': remaining,
                'minutes': remaining // 60,
                'seconds': remaining % 60
            })
            
            await asyncio.sleep(1)
            remaining -= 1
        
        # Timer finished
        if timer_id in self.active_timers:
            await self._timer_finished(timer_id)
    
    async def _timer_finished(self, timer_id: str):
        """Handle timer completion.
        
        Args:
            timer_id: Timer identifier
        """
        logger.info(f"Timer '{timer_id}' finished")
        
        # Publish timer finished event
        self.event_bus.publish('timer_finished', {
            'timer_id': timer_id
        })
        
        # Notify user
        if timer_id == 'pomodoro':
            self.event_bus.publish('tts_request', {
                'text': "Pomodoro timer finished! Time for a break."
            })
        else:
            self.event_bus.publish('tts_request', {
                'text': "Timer finished!"
            })
        
        # Cleanup
        if timer_id in self.active_timers:
            del self.active_timers[timer_id]
        if timer_id in self.timer_tasks:
            del self.timer_tasks[timer_id]
    
    async def stop_timer(self, timer_id: str):
        """Stop a specific timer.
        
        Args:
            timer_id: Timer identifier
        """
        if timer_id in self.timer_tasks:
            self.timer_tasks[timer_id].cancel()
            del self.timer_tasks[timer_id]
        
        if timer_id in self.active_timers:
            del self.active_timers[timer_id]
        
        logger.info(f"Timer '{timer_id}' stopped")
        
        self.event_bus.publish('timer_stopped', {
            'timer_id': timer_id
        })
    
    async def stop_all_timers(self):
        """Stop all active timers."""
        timer_ids = list(self.active_timers.keys())
        for timer_id in timer_ids:
            await self.stop_timer(timer_id)
        
        logger.info("All timers stopped")
    
    def get_timer_status(self, timer_id: str) -> Dict[str, Any]:
        """Get status of a timer.
        
        Args:
            timer_id: Timer identifier
            
        Returns:
            Timer status dictionary or None
        """
        return self.active_timers.get(timer_id)
    
    async def shutdown(self):
        """Shutdown timer plugin."""
        await self.stop_all_timers()
        await super().shutdown()

