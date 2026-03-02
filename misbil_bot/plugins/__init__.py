"""Plugin system for Misbil Bot.

Plugins can extend functionality by:
- Subscribing to events
- Registering commands
- Adding UI elements
- Extending LLM context
"""

from misbil_bot.plugins.base import BasePlugin

__all__ = ['BasePlugin']

