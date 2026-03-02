"""
Configuration management.
"""

import yaml
import logging
from pathlib import Path
from typing import Dict, Any

logger = logging.getLogger(__name__)


def load_config(config_path: str) -> Dict[str, Any]:
    """Load configuration from YAML file.
    
    Args:
        config_path: Path to configuration file
        
    Returns:
        Configuration dictionary
    """
    config_path = Path(config_path).expanduser()
    
    if not config_path.exists():
        logger.warning(f"Config file not found: {config_path}, using defaults")
        return get_default_config()
    
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        logger.info(f"Configuration loaded from: {config_path}")
        return config
        
    except Exception as e:
        logger.error(f"Failed to load config: {e}, using defaults")
        return get_default_config()


def get_default_config() -> Dict[str, Any]:
    """Get default configuration.
    
    Returns:
        Default configuration dictionary
    """
    return {
        'audio_input': {
            'sample_rate': 16000,
            'channels': 1,
            'chunk_size': 1024,
            'device': None
        },
        'wake_word': {
            'keyword_path': None,
            'access_key': None,
            'sensitivity': 0.5
        },
        'stt': {
            'model_size': 'base',
            'device': 'cpu',
            'language': None
        },
        'llm': {
            'model_path': 'models/llm/model.gguf',
            'n_ctx': 2048,
            'n_threads': 4,
            'temperature': 0.7,
            'top_p': 0.9,
            'system_prompt': "You are Misbil, a helpful AI assistant. Be concise and friendly."
        },
        'tts': {
            'voice': 'en_US-lessac-medium',
            'sample_rate': 22050
        },
        'ui': {
            'width': 720,
            'height': 720,
            'fullscreen': True,
            'theme': 'dark'
        }
    }

