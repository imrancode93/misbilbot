"""
Base plugin class for Misbil Bot plugins.
"""

import logging
from abc import ABC, abstractmethod
from typing import Dict, Any

from misbil_bot.event_bus import EventBus

logger = logging.getLogger(__name__)


class BasePlugin(ABC):
    """Base class for all plugins."""
    
    def __init__(self, config: Dict[str, Any], event_bus: EventBus):
        """Initialize plugin.
        
        Args:
            config: Plugin configuration
            event_bus: Event bus for communication
        """
        self.config = config
        self.event_bus = event_bus
        self.initialized = False
        self.name = self.__class__.__name__
    
    @abstractmethod
    async def initialize(self):
        """Initialize the plugin."""
        pass
    
    async def start(self):
        """Start the plugin (default implementation)."""
        logger.info(f"Plugin '{self.name}' started")
    
    async def shutdown(self):
        """Shutdown the plugin."""
        logger.info(f"Plugin '{self.name}' shut down")
    
    def publish_event(self, event_type: str, data: Dict[str, Any] = None):
        """Publish an event to the event bus.
        
        Args:
            event_type: Event type
            data: Event data
        """
        self.event_bus.publish(event_type, data)

