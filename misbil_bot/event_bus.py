"""
Event Bus - Decoupled communication between modules.

Implements publish-subscribe pattern for event-driven architecture.
"""

import asyncio
import logging
from typing import Dict, Any, Callable, List
from collections import defaultdict

logger = logging.getLogger(__name__)


class EventBus:
    """Event bus for module communication."""
    
    def __init__(self):
        """Initialize event bus."""
        self.subscribers: Dict[str, List[Callable]] = defaultdict(list)
        self.event_queue = asyncio.Queue()
        self.running = False
        self._task = None
    
    def subscribe(self, event_type: str, handler: Callable):
        """Subscribe to an event type.
        
        Args:
            event_type: Type of event (e.g., 'wake_word_detected')
            handler: Async function to handle the event
        """
        self.subscribers[event_type].append(handler)
        logger.info(f"📡 Subscribed to '{event_type}' (total subscribers: {len(self.subscribers[event_type])})")
    
    def unsubscribe(self, event_type: str, handler: Callable):
        """Unsubscribe from an event type.
        
        Args:
            event_type: Type of event
            handler: Handler to remove
        """
        if handler in self.subscribers[event_type]:
            self.subscribers[event_type].remove(handler)
            logger.debug(f"Unsubscribed from '{event_type}'")
    
    def publish(self, event_type: str, data: Dict[str, Any] = None):
        """Publish an event.
        
        Args:
            event_type: Type of event
            data: Event data dictionary
        """
        if data is None:
            data = {}
        
        event = {
            'type': event_type,
            'data': data
        }
        
        self.event_queue.put_nowait(event)
        subscribers_count = len(self.subscribers.get(event_type, []))
        # Only log important events, not high-frequency ones like audio_chunk
        if event_type not in ['audio_chunk']:
            logger.debug(f"📤 Published event '{event_type}' (subscribers: {subscribers_count})")
        if subscribers_count == 0 and event_type not in ['audio_chunk']:
            logger.warning(f"⚠️ WARNING: No subscribers for '{event_type}' - event will be ignored!")
    
    async def start(self):
        """Start event bus processing."""
        self.running = True
        self._task = asyncio.create_task(self._process_events())
        logger.info("Event bus started")
    
    async def stop(self):
        """Stop event bus processing."""
        self.running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Event bus stopped")
    
    async def _process_events(self):
        """Process events from queue."""
        while self.running:
            try:
                # Wait for event with timeout
                event = await asyncio.wait_for(
                    self.event_queue.get(),
                    timeout=1.0
                )
                
                event_type = event['type']
                event_data = event['data']
                
                # Notify all subscribers
                handlers = self.subscribers.get(event_type, [])
                if not handlers:
                    if event_type not in ['audio_chunk']:  # Don't spam for audio_chunk
                        logger.warning(f"⚠️ No subscribers for event '{event_type}' - event ignored!")
                else:
                    # Only log important events
                    if event_type not in ['audio_chunk']:
                        logger.debug(f"📨 Processing event '{event_type}' with {len(handlers)} handler(s)")
                    for i, handler in enumerate(handlers):
                        try:
                            if asyncio.iscoroutinefunction(handler):
                                await handler(event_data)
                            else:
                                handler(event_data)
                        except Exception as e:
                            logger.error(
                                f"❌ Error in handler for '{event_type}': {e}",
                                exc_info=True
                            )
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Error processing event: {e}", exc_info=True)

