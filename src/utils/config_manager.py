"""
Configuration manager for handling application configurations.
"""

import json
import os
from typing import List, Dict, Any, Optional
from pathlib import Path

from ..models.app_config import AppConfig


class ConfigManager:
    """
    Manages application configurations including loading, saving, and validation.
    """
    
    def __init__(self, config_file: str = "config/apps.json"):
        """
        Initialize the configuration manager.
        
        Args:
            config_file: Path to the configuration file
        """
        self.config_file = config_file
        self.config_dir = os.path.dirname(config_file)
        self._ensure_config_dir()
    
    def _ensure_config_dir(self) -> None:
        """Ensure the configuration directory exists."""
        if self.config_dir and not os.path.exists(self.config_dir):
            os.makedirs(self.config_dir, exist_ok=True)
    
    def load_configs(self) -> List[AppConfig]:
        """
        Load all application configurations from file.
        
        Returns:
            List of AppConfig objects
        """
        if not os.path.exists(self.config_file):
            # Create default config file with one example app
            default_cfgs = [AppConfig.create_default(name="Example App")]
            self.save_configs(default_cfgs)
            return default_cfgs
        
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if not content:
                    raise json.JSONDecodeError("empty", doc="", pos=0)
                # Try parse JSON
                data = json.loads(content)
            
            # Support legacy formats: either {"applications": [...]} or just a list [...]
            apps_payload = []
            if isinstance(data, dict) and 'applications' in data:
                apps_payload = data.get('applications', [])
            elif isinstance(data, list):
                apps_payload = data
            else:
                apps_payload = []

            # If no applications, initialize defaults
            if not apps_payload:
                default_cfgs = [AppConfig.create_default(name="Example App")]
                self.save_configs(default_cfgs)
                return default_cfgs

            configs = []
            for app_data in apps_payload:
                try:
                    config = AppConfig.from_dict(app_data)
                    if config.validate():
                        configs.append(config)
                except Exception as e:
                    print(f"Warning: Failed to load config for {app_data.get('name', 'unknown')}: {e}")
            
            return configs
        
        except Exception as e:
            print(f"Error loading configurations: {e}")
            # Create default on parse error
            default_cfgs = [AppConfig.create_default(name="Example App")]
            self.save_configs(default_cfgs)
            return default_cfgs
    
    def save_configs(self, configs: List[AppConfig]) -> bool:
        """
        Save application configurations to file.
        
        Args:
            configs: List of AppConfig objects to save
            
        Returns:
            True if successful, False otherwise
        """
        try:
            self._ensure_config_dir()
            
            data = {
                'version': '2.0',
                'applications': [config.to_dict() for config in configs]
            }
            
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            return True
        
        except Exception as e:
            print(f"Error saving configurations: {e}")
            return False
    
    def add_config(self, config: AppConfig) -> bool:
        """
        Add a new application configuration.
        
        Args:
            config: AppConfig object to add
            
        Returns:
            True if successful, False otherwise
        """
        if not config.validate():
            return False
        
        configs = self.load_configs()
        
        # Check for duplicate names
        for existing_config in configs:
            if existing_config.name == config.name:
                return False
        
        configs.append(config)
        return self.save_configs(configs)
    
    def update_config(self, old_name: str, new_config: AppConfig) -> bool:
        """
        Update an existing application configuration.
        
        Args:
            old_name: Name of the configuration to update
            new_config: New configuration data
            
        Returns:
            True if successful, False otherwise
        """
        if not new_config.validate():
            return False
        
        configs = self.load_configs()
        
        for i, config in enumerate(configs):
            if config.name == old_name:
                configs[i] = new_config
                return self.save_configs(configs)
        
        return False
    
    def remove_config(self, name: str) -> bool:
        """
        Remove an application configuration.
        
        Args:
            name: Name of the configuration to remove
            
        Returns:
            True if successful, False otherwise
        """
        configs = self.load_configs()
        original_length = len(configs)
        
        configs = [config for config in configs if config.name != name]
        
        if len(configs) < original_length:
            return self.save_configs(configs)
        
        return False
    
    def get_config(self, name: str) -> Optional[AppConfig]:
        """
        Get a specific application configuration by name.
        
        Args:
            name: Name of the configuration to retrieve
            
        Returns:
            AppConfig object if found, None otherwise
        """
        configs = self.load_configs()
        
        for config in configs:
            if config.name == name:
                return config
        
        return None
