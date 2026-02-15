"""Configuration management for TextReader."""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional


class Config:
    """Application configuration manager."""
    
    DEFAULT_CONFIG = {
        "tts": {
            "engine": "local",
            "local_engine": "pyttsx3",
            "voice": "default",
            "rate": 150,
            "volume": 1.0
        },
        "audio": {
            "format": "mp3",
            "bitrate": "128k",
            "max_file_size_mb": 50,
            "chunk_by": "chapter"
        },
        "library": {
            "storage_path": "~/textreader/library",
            "metadata_path": "~/textreader/metadata.json",
            "max_total_size_mb": 500,
            "auto_cleanup": True
        },
        "sync": {
            "enabled": False,
            "method": "local",
            "local_server_port": 8001,
            "auto_sync": False,
            "sync_audio": True,
            "sync_positions": True,
            "conflict_resolution": "most_recent",
            "max_file_size_mb": 100,
            "device_registry_path": "~/textreader/devices.json"
        },
        "api": {
            "enabled": True,
            "auth_required": False,
            "auth_token": "",
            "allow_external": False,
            "jobs_path": "~/.textreader/jobs.json",
            "keys_path": "~/.textreader/api_keys.json",
            "feeds_path": "~/.textreader/feeds.json"
        },
        "auth": {
            "enabled": False,
            "require_auth_for_api": True,
            "require_auth_for_web": False,
            "allowed_users": {}
        },
        "watcher": {
            "enabled": False,
            "watch_paths": [],
            "auto_convert": False
        },
        "feeds": {
            "enabled": True,
            "check_interval": 300
        },
        "web": {
            "host": "0.0.0.0",
            "port": 5000
        },
        "batch": {
            "concurrent_downloads": 3,
            "continue_on_error": True
        },
        "logging": {
            "level": "INFO",
            "file": "~/textreader/textreader.log"
        }
    }
    
    def __init__(self, config_path: Optional[str] = None):
        """Initialize configuration.
        
        Args:
            config_path: Path to config file. Defaults to ~/.textreader/config.json
        """
        if config_path is None:
            config_path = os.path.expanduser("~/.textreader/config.json")
        
        self.config_path = Path(config_path)
        self.config: Dict[str, Any] = self.DEFAULT_CONFIG.copy()
        
        self._ensure_config_dir()
        self._load_or_create()
    
    def _ensure_config_dir(self):
        """Ensure configuration directory exists."""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
    
    def _load_or_create(self):
        """Load existing config or create default."""
        if self.config_path.exists():
            self._load()
        else:
            self._save()
    
    def _load(self):
        """Load configuration from file."""
        try:
            with open(self.config_path, 'r') as f:
                loaded_config = json.load(f)
                self._merge_config(loaded_config)
        except Exception as e:
            print(f"Warning: Could not load config: {e}. Using defaults.")
    
    def _merge_config(self, loaded_config: Dict[str, Any]):
        """Merge loaded config with defaults."""
        def deep_merge(base: Dict, override: Dict) -> Dict:
            result = base.copy()
            for key, value in override.items():
                if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                    result[key] = deep_merge(result[key], value)
                else:
                    result[key] = value
            return result
        
        self.config = deep_merge(self.DEFAULT_CONFIG, loaded_config)
    
    def _save(self):
        """Save configuration to file."""
        try:
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=2)
        except Exception as e:
            print(f"Warning: Could not save config: {e}")
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """Get configuration value by dot-separated path.
        
        Args:
            key_path: Dot-separated path (e.g., 'tts.engine')
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        keys = key_path.split('.')
        value = self.config
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value
    
    def set(self, key_path: str, value: Any, save: bool = True):
        """Set configuration value by dot-separated path.
        
        Args:
            key_path: Dot-separated path (e.g., 'tts.engine')
            value: Value to set
            save: Whether to save config to file
        """
        keys = key_path.split('.')
        config = self.config
        
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        
        config[keys[-1]] = value
        
        if save:
            self._save()
    
    def get_library_path(self) -> Path:
        """Get expanded library storage path."""
        path = self.get('library.storage_path', '~/textreader/library')
        return Path(os.path.expanduser(path))
    
    def get_metadata_path(self) -> Path:
        """Get expanded metadata file path."""
        path = self.get('library.metadata_path', '~/textreader/metadata.json')
        return Path(os.path.expanduser(path))
    
    def get_log_path(self) -> Path:
        """Get expanded log file path."""
        path = self.get('logging.file', '~/textreader/textreader.log')
        return Path(os.path.expanduser(path))
    
    def get_device_registry_path(self) -> Path:
        """Get expanded device registry file path."""
        path = self.get('sync.device_registry_path', '~/textreader/devices.json')
        return Path(os.path.expanduser(path))

