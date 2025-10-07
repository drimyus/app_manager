"""
Application configuration model.
"""

from dataclasses import dataclass, asdict, field
from typing import Optional, Dict, Any, List
import json
import os


@dataclass
class VenvConfig:
    """
    Virtual environment configuration.
    """
    name: str
    path: str
    is_active: bool = False


@dataclass
class EnvVarSet:
    """
    Named environment variable set.
    """
    name: str
    variables: Dict[str, str] = field(default_factory=dict)
    is_active: bool = False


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
    # Legacy/simple fields (kept for backward compatibility)
    venv_path: str
    env_vars: Dict[str, str] = field(default_factory=dict)
    # New fields
    venv_configs: List[VenvConfig] = field(default_factory=list)
    global_env_vars: Dict[str, str] = field(default_factory=dict)
    env_var_sets: List[EnvVarSet] = field(default_factory=list)
    working_dir: Optional[str] = None
    args: str = ""
    auto_restart: bool = False
    
    def __post_init__(self):
        """Initialize defaults and migrate legacy fields."""
        # Normalize working_dir
        if self.working_dir is None:
            self.working_dir = ""
        if self.working_dir is None:
            self.working_dir = ""

        # Migrate legacy single venv to multi-venv list
        if self.venv_path and not self.venv_configs:
            self.venv_configs = [VenvConfig(name="Default", path=self.venv_path, is_active=True)]

        # Coerce venv_configs elements to VenvConfig if loaded from dicts
        coerced_venvs: List[VenvConfig] = []
        for v in self.venv_configs:
            if isinstance(v, VenvConfig):
                coerced_venvs.append(v)
            elif isinstance(v, dict):
                coerced_venvs.append(VenvConfig(**v))
        if coerced_venvs:
            self.venv_configs = coerced_venvs

        # Ensure at least one venv config exists
        if not self.venv_configs:
            # Create an empty default so UI can guide user
            self.venv_configs = [VenvConfig(name="Default", path="", is_active=True)]

        # Coerce env_var_sets elements to EnvVarSet if loaded from dicts
        coerced_sets: List[EnvVarSet] = []
        for s in self.env_var_sets:
            if isinstance(s, EnvVarSet):
                coerced_sets.append(s)
            elif isinstance(s, dict):
                # Handle possible keys 'variables' and 'is_active'
                coerced_sets.append(EnvVarSet(**s))
        if coerced_sets:
            self.env_var_sets = coerced_sets

        # Migrate legacy env vars to a default set
        if self.env_vars and not self.env_var_sets:
            self.env_var_sets = [EnvVarSet(name="Default", variables=self.env_vars.copy(), is_active=True)]

        # Ensure at least one env var set exists
        if not self.env_var_sets:
            self.env_var_sets = [EnvVarSet(name="Default", variables={}, is_active=True)]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert the configuration to a dictionary, syncing legacy snapshots."""
        data = asdict(self)
        # Keep legacy/simple fields in sync for consumers that expect them
        data["venv_path"] = self.get_active_venv_path()
        data["env_vars"] = self.get_effective_env_vars()
        return data
    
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
    
    # ---------- Helpers ----------
    def get_active_venv(self) -> VenvConfig:
        for v in self.venv_configs:
            if v.is_active:
                return v
        return self.venv_configs[0]

    def get_active_venv_path(self) -> str:
        v = self.get_active_venv()
        return v.path or ""

    def set_active_venv(self, name: str) -> bool:
        found = False
        for v in self.venv_configs:
            if v.name == name:
                v.is_active = True
                found = True
            else:
                v.is_active = False
        return found

    def get_active_env_set(self) -> EnvVarSet:
        for s in self.env_var_sets:
            if s.is_active:
                return s
        return self.env_var_sets[0]

    def set_active_env_set(self, name: str) -> bool:
        found = False
        for s in self.env_var_sets:
            if s.name == name:
                s.is_active = True
                found = True
            else:
                s.is_active = False
        return found

    def get_effective_env_vars(self) -> Dict[str, str]:
        env = dict(self.global_env_vars or {})
        env.update(self.get_active_env_set().variables or {})
        return env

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
        # Do not require venv at persistence time; runtime validates paths
        return True

    # ---------- Defaults ----------
    @classmethod
    def create_default(cls, name: str = "New Application") -> 'AppConfig':
        """Create a sensible default config template."""
        # Try to detect a nearby venv
        candidates = ["venv", ".venv", "env", ".env", os.path.expanduser("~/venv"), os.path.expanduser("~/.venv")]
        detected = ""
        for p in candidates:
            if os.path.exists(p):
                py = os.path.join(p, "bin", "python")
                if not os.path.exists(py):
                    py = os.path.join(p, "Scripts", "python.exe")
                if os.path.exists(py):
                    detected = os.path.abspath(p)
                    break

        cfg = cls(
            name=name,
            script_path="",
            venv_path=detected,
            env_vars={},
            venv_configs=[VenvConfig(name="Default", path=detected, is_active=True)],
            global_env_vars={},
            env_var_sets=[EnvVarSet(name="Default", variables={}, is_active=True)],
            working_dir="",
            args="",
            auto_restart=False,
        )
        return cfg
