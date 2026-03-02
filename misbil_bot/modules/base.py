"""
Base module class for all Misbil Bot modules.
"""

import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any

from misbil_bot.event_bus import EventBus

logger = logging.getLogger(__name__)


class BaseModule(ABC):
    """Base class for all modules."""
    
    def __init__(self, config: Dict[str, Any], event_bus: EventBus):
        """Initialize module.
        
        Args:
            config: Module configuration
            event_bus: Event bus for communication
        """
        self.config = config
        self.event_bus = event_bus
        self.initialized = False
        self.running = False
    
    @abstractmethod
    async def initialize(self):
        """Initialize the module."""
        pass
    
    async def start(self):
        """Start the module (default implementation)."""
        self.running = True
        logger.info(f"{self.__class__.__name__} started")
        # Keep running until shutdown
        while self.running:
            await asyncio.sleep(1.0)
    
    async def shutdown(self):
        """Shutdown the module."""
        self.running = False
        logger.info(f"{self.__class__.__name__} shut down")
    
    def publish_event(self, event_type: str, data: Dict[str, Any] = None):
        """Publish an event to the event bus.
        
        Args:
            event_type: Event type
            data: Event data
        """
        self.event_bus.publish(event_type, data)

