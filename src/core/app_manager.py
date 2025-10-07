"""
Main application manager that coordinates configuration and process management.
"""

from typing import List, Optional, Dict, Any, Callable
import os

from ..models.app_config import AppConfig
from ..utils.config_manager import ConfigManager
from .process_manager import ProcessManager


class AppManager:
    """
    Main application manager that provides a unified interface for managing
    Python applications including their configurations and processes.
    """
    
    def __init__(self, config_file: str = "config/apps.json"):
        """
        Initialize the application manager.
        
        Args:
            config_file: Path to the configuration file
        """
        self.config_manager = ConfigManager(config_file)
        self.process_manager = ProcessManager()
        self._status_callbacks: List[Callable[[str, Dict[str, Any]], None]] = []
    
    def get_all_configs(self) -> List[AppConfig]:
        """
        Get all application configurations.
        
        Returns:
            List of AppConfig objects
        """
        return self.config_manager.load_configs()
    
    def add_app_config(self, config: AppConfig) -> bool:
        """
        Add a new application configuration.
        
        Args:
            config: Application configuration to add
            
        Returns:
            True if added successfully, False otherwise
        """
        if not self._validate_paths(config):
            return False
        
        success = self.config_manager.add_config(config)
        if success:
            self._notify_status_change(config.name, self.get_app_status(config.name))
        return success
    
    def update_app_config(self, old_name: str, new_config: AppConfig) -> bool:
        """
        Update an existing application configuration.
        
        Args:
            old_name: Current name of the configuration
            new_config: New configuration data
            
        Returns:
            True if updated successfully, False otherwise
        """
        if not self._validate_paths(new_config):
            return False
        
        # Stop the app if it's running and the name changed
        if old_name != new_config.name and self.is_app_running(old_name):
            self.stop_app(old_name)
        
        success = self.config_manager.update_config(old_name, new_config)
        if success:
            self._notify_status_change(new_config.name, self.get_app_status(new_config.name))
        return success
    
    def remove_app_config(self, name: str) -> bool:
        """
        Remove an application configuration.
        
        Args:
            name: Name of the configuration to remove
            
        Returns:
            True if removed successfully, False otherwise
        """
        # Stop the app if it's running
        if self.is_app_running(name):
            self.stop_app(name)
        
        success = self.config_manager.remove_config(name)
        if success:
            self._notify_status_change(name, {'running': False, 'removed': True})
        return success
    
    def get_app_config(self, name: str) -> Optional[AppConfig]:
        """
        Get a specific application configuration.
        
        Args:
            name: Name of the configuration
            
        Returns:
            AppConfig object if found, None otherwise
        """
        return self.config_manager.get_config(name)
    
    def start_app(self, name: str) -> bool:
        """
        Start an application by name.
        
        Args:
            name: Name of the application to start
            
        Returns:
            True if started successfully, False otherwise
        """
        config = self.get_app_config(name)
        if not config:
            return False
        
        if not self._validate_paths(config):
            return False
        
        success = self.process_manager.start_app(config)
        if success:
            self._notify_status_change(name, self.get_app_status(name))
        return success
    
    def stop_app(self, name: str, force: bool = False) -> bool:
        """
        Stop a running application.
        
        Args:
            name: Name of the application to stop
            force: Whether to force kill the process
            
        Returns:
            True if stopped successfully, False otherwise
        """
        success = self.process_manager.stop_app(name, force)
        if success:
            self._notify_status_change(name, self.get_app_status(name))
        return success
    
    def restart_app(self, name: str) -> bool:
        """
        Restart an application.
        
        Args:
            name: Name of the application to restart
            
        Returns:
            True if restarted successfully, False otherwise
        """
        config = self.get_app_config(name)
        if not config:
            return False
        
        if not self._validate_paths(config):
            return False
        
        success = self.process_manager.restart_app(config)
        if success:
            self._notify_status_change(name, self.get_app_status(name))
        return success
    
    def is_app_running(self, name: str) -> bool:
        """
        Check if an application is running.
        
        Args:
            name: Name of the application
            
        Returns:
            True if running, False otherwise
        """
        return self.process_manager.is_app_running(name)
    
    def get_app_status(self, name: str) -> Dict[str, Any]:
        """
        Get detailed status information for an application.
        
        Args:
            name: Name of the application
            
        Returns:
            Dictionary containing status information
        """
        status = self.process_manager.get_app_status(name)
        config = self.get_app_config(name)
        
        if config:
            # Resolve active venv path (supports both legacy and new model)
            active_venv_path = getattr(config, "get_active_venv_path", lambda: config.venv_path)()
            status.update({
                'config_valid': self._validate_paths(config),
                'script_exists': os.path.exists(config.script_path),
                'venv_exists': os.path.exists(active_venv_path),
                'auto_restart': config.auto_restart
            })
        else:
            status.update({
                'config_valid': False,
                'script_exists': False,
                'venv_exists': False,
                'auto_restart': False
            })
        
        return status
    
    def get_app_output(self, name: str, include_errors: bool = True) -> List[str]:
        """
        Get output lines for an application.
        
        Args:
            name: Name of the application
            include_errors: Whether to include error lines
            
        Returns:
            List of output lines
        """
        return self.process_manager.get_app_output(name, include_errors)
    
    def get_running_apps(self) -> List[str]:
        """
        Get list of currently running application names.
        
        Returns:
            List of application names
        """
        return self.process_manager.get_running_apps()
    
    def get_all_app_statuses(self) -> Dict[str, Dict[str, Any]]:
        """
        Get status information for all configured applications.
        
        Returns:
            Dictionary mapping app names to their status information
        """
        statuses = {}
        for config in self.get_all_configs():
            statuses[config.name] = self.get_app_status(config.name)
        return statuses
    
    def add_output_callback(self, app_name: str, callback: Callable[[str, bool], None]) -> None:
        """
        Add a callback for output notifications.
        
        Args:
            app_name: Name of the application
            callback: Callback function that receives (line, is_error)
        """
        self.process_manager.add_output_callback(app_name, callback)
    
    def remove_output_callback(self, app_name: str, callback: Callable[[str, bool], None]) -> None:
        """
        Remove an output callback.
        
        Args:
            app_name: Name of the application
            callback: Callback function to remove
        """
        self.process_manager.remove_output_callback(app_name, callback)
    
    def add_status_callback(self, callback: Callable[[str, Dict[str, Any]], None]) -> None:
        """
        Add a callback for status change notifications.
        
        Args:
            callback: Callback function that receives (app_name, status_dict)
        """
        self._status_callbacks.append(callback)
    
    def remove_status_callback(self, callback: Callable[[str, Dict[str, Any]], None]) -> None:
        """
        Remove a status callback.
        
        Args:
            callback: Callback function to remove
        """
        try:
            self._status_callbacks.remove(callback)
        except ValueError:
            pass
    
    def _validate_paths(self, config: AppConfig) -> bool:
        """
        Validate that the paths in the configuration exist.
        
        Args:
            config: Application configuration to validate
            
        Returns:
            True if paths are valid, False otherwise
        """
        if not os.path.exists(config.script_path):
            print(f"Script path does not exist: {config.script_path}")
            return False
        
        active_venv_path = getattr(config, "get_active_venv_path", lambda: config.venv_path)()
        if not os.path.exists(active_venv_path):
            print(f"Virtual environment path does not exist: {active_venv_path}")
            return False
        
        # Check for Python executable in venv
        python_executable = os.path.join(active_venv_path, 'bin', 'python')
        if not os.path.exists(python_executable):
            python_executable = os.path.join(active_venv_path, 'Scripts', 'python.exe')
            if not os.path.exists(python_executable):
                print(f"Python executable not found in venv: {active_venv_path}")
                return False
        
        return True
    
    def _notify_status_change(self, app_name: str, status: Dict[str, Any]) -> None:
        """
        Notify status callbacks about status changes.
        
        Args:
            app_name: Name of the application
            status: Status information
        """
        for callback in self._status_callbacks:
            try:
                callback(app_name, status)
            except Exception as e:
                print(f"Error in status callback: {e}")
    
    def shutdown(self) -> None:
        """Shutdown the application manager."""
        self.process_manager.shutdown()
