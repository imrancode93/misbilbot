"""
Example plugin for Misbil Bot.

This demonstrates how to create a custom plugin.
"""

import logging
from misbil_bot.plugins.base import BasePlugin

logger = logging.getLogger(__name__)


class ExamplePlugin(BasePlugin):
    """Example plugin that responds to specific commands."""
    
    async def initialize(self):
        """Initialize the plugin."""
        # Subscribe to transcription events
        self.event_bus.subscribe('transcription_complete', self._on_transcription)
        self.initialized = True
        logger.info("Example plugin initialized")
    
    async def _on_transcription(self, event_data: dict):
        """Handle transcription events."""
        text = event_data.get('text', '').lower()
        
        # Check for specific commands
        if 'example command' in text:
            logger.info("Example plugin detected command")
            # Do something
            # Could publish custom event or modify LLM context
    
    async def shutdown(self):
        """Shutdown the plugin."""
        await super().shutdown()
        # Cleanup if needed

