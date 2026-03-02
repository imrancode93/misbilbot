"""
Main entry point for Misbil Bot.

Initializes all modules and starts the event-driven system.
"""

import asyncio
import logging
import signal
import sys
from pathlib import Path

from misbil_bot.controller import SystemController
from misbil_bot.utils.config import load_config
from misbil_bot.utils.logger import setup_logging

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)


class MisbilBot:
    """Main application class."""
    
    def __init__(self, config_path: str = None):
        """Initialize Misbil Bot.
        
        Args:
            config_path: Path to configuration file. Defaults to config/config.yaml
        """
        if config_path is None:
            config_path = Path(__file__).parent.parent / "config" / "config.yaml"
        
        self.config = load_config(config_path)
        self.controller = None
        self.running = False
        
    async def start(self):
        """Start the bot."""
        logger.info("Starting Misbil Bot...")
        
        try:
            self.controller = SystemController(self.config)
            await self.controller.initialize()
            self.running = True
            
            # Setup signal handlers
            loop = asyncio.get_event_loop()
            for sig in (signal.SIGTERM, signal.SIGINT):
                loop.add_signal_handler(sig, self._shutdown)
            
            logger.info("Misbil Bot started successfully!")
            
            # Run main loop
            await self.controller.run()
            
        except Exception as e:
            logger.error(f"Failed to start Misbil Bot: {e}", exc_info=True)
            raise
        finally:
            await self.shutdown()
    
    def _shutdown(self):
        """Handle shutdown signal."""
        logger.info("Shutdown signal received...")
        self.running = False
        if self.controller:
            asyncio.create_task(self.controller.shutdown())
    
    async def shutdown(self):
        """Clean shutdown."""
        logger.info("Shutting down Misbil Bot...")
        if self.controller:
            await self.controller.shutdown()
        logger.info("Misbil Bot stopped.")


def main():
    """Entry point."""
    try:
        bot = MisbilBot()
        asyncio.run(bot.start())
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

