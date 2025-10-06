"""
Application configuration model.
"""

from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any
import json


@dataclass
class AppConfig:
    """
    Configuration model for a Python application.
    
    Attributes:
        name: Display name of the application
        script_path: Path to the main Python script
        venv_path: Path to the virtual environment
        working_dir: Working directory for the application
        args: Command line arguments for the script
        env_vars: Environment variables to set
        auto_restart: Whether to auto-restart on crash
    """
    name: str
    script_path: str
    venv_path: str
    working_dir: Optional[str] = None
    args: str = ""
    env_vars: Dict[str, str] = None
    auto_restart: bool = False
    
    def __post_init__(self):
        """Initialize default values after object creation."""
        if self.env_vars is None:
            self.env_vars = {}
        if self.working_dir is None:
            self.working_dir = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert the configuration to a dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AppConfig':
        """Create an AppConfig instance from a dictionary."""
        return cls(**data)
    
    def to_json(self) -> str:
        """Convert the configuration to JSON string."""
        return json.dumps(self.to_dict(), indent=2)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'AppConfig':
        """Create an AppConfig instance from JSON string."""
        data = json.loads(json_str)
        return cls.from_dict(data)
    
    def validate(self) -> bool:
        """
        Validate the configuration.
        
        Returns:
            True if configuration is valid, False otherwise
        """
        if not self.name or not self.name.strip():
            return False
        if not self.script_path or not self.script_path.strip():
            return False
        if not self.venv_path or not self.venv_path.strip():
            return False
        return True
