"""
Configuration management for Facebook Group Research
"""

import yaml
from pathlib import Path
from typing import Any, Dict, Optional


class Config:
    """Configuration manager for the application"""

    def __init__(self, config_path: str = "config/settings.yaml"):
        self.config_path = Path(config_path)
        self._config: Dict[str, Any] = {}
        self._load_config()

    def _load_config(self) -> None:
        """Load configuration from YAML file"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self._config = yaml.safe_load(f) or {}
        except FileNotFoundError:
            print(f"Config file not found: {self.config_path}")
            self._config = {}
        except yaml.YAMLError as e:
            print(f"Error parsing config file: {e}")
            self._config = {}

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation

        Args:
            key: Dot notation key (e.g., "facebook.base_url")
            default: Default value if key not found

        Returns:
            Configuration value or default
        """
        keys = key.split('.')
        value = self._config

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def set(self, key: str, value: Any) -> None:
        """
        Set configuration value using dot notation

        Args:
            key: Dot notation key
            value: Value to set
        """
        keys = key.split('.')
        config = self._config

        # Navigate to the nested dictionary
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]

        # Set the value
        config[keys[-1]] = value

    def save(self, path: Optional[str] = None) -> bool:
        """
        Save configuration to file

        Args:
            path: Optional path to save to (defaults to original path)

        Returns:
            True if successful, False otherwise
        """
        save_path = Path(path) if path else self.config_path

        try:
            save_path.parent.mkdir(parents=True, exist_ok=True)
            with open(save_path, 'w', encoding='utf-8') as f:
                yaml.dump(self._config, f, default_flow_style=False, allow_unicode=True)
            return True
        except Exception as e:
            print(f"Error saving config: {e}")
            return False

    def reload(self) -> None:
        """Reload configuration from file"""
        self._load_config()

    def get_all(self) -> Dict[str, Any]:
        """Get entire configuration dictionary"""
        return self._config.copy()

    def update(self, updates: Dict[str, Any]) -> None:
        """
        Update multiple configuration values

        Args:
            updates: Dictionary of updates (can use dot notation keys)
        """
        for key, value in updates.items():
            self.set(key, value)

    def validate(self) -> bool:
        """
        Validate required configuration settings

        Returns:
            True if configuration is valid, False otherwise
        """
        required_keys = [
            "facebook.base_url",
            "facebook.login_url",
            "search.keywords",
            "audit.posts_to_check",
            "reporting.output_file"
        ]

        missing_keys = []
        for key in required_keys:
            if self.get(key) is None:
                missing_keys.append(key)

        if missing_keys:
            print(f"Missing required configuration keys: {missing_keys}")
            return False

        return True


# Global configuration instance
config = Config()