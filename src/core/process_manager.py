"""
Process manager for handling Python application processes.
"""

import os
import subprocess
import signal
import time
import threading
from typing import Optional, Dict, List, Callable
from pathlib import Path
import psutil

from ..models.app_config import AppConfig


class ProcessInfo:
    """Information about a running process."""
    
    def __init__(self, process: subprocess.Popen, config: AppConfig):
        """
        Initialize process information.
        
        Args:
            process: The subprocess.Popen object
            config: Application configuration
        """
        self.process = process
        self.config = config
        self.start_time = time.time()
        self.output_lines: List[str] = []
        self.error_lines: List[str] = []
        self.max_lines = 1000  # Maximum lines to keep in memory
        self._output_lock = threading.Lock()
    
    def add_output_line(self, line: str, is_error: bool = False) -> None:
        """
        Add an output line to the buffer.
        
        Args:
            line: Output line to add
            is_error: Whether this is an error line
        """
        with self._output_lock:
            if is_error:
                self.error_lines.append(line)
                if len(self.error_lines) > self.max_lines:
                    self.error_lines.pop(0)
            else:
                self.output_lines.append(line)
                if len(self.output_lines) > self.max_lines:
                    self.output_lines.pop(0)
    
    def get_output(self, include_errors: bool = True) -> List[str]:
        """
        Get all output lines.
        
        Args:
            include_errors: Whether to include error lines
            
        Returns:
            List of output lines
        """
        with self._output_lock:
            if include_errors:
                return self.output_lines + self.error_lines
            return self.output_lines.copy()
    
    def is_running(self) -> bool:
        """Check if the process is still running."""
        return self.process.poll() is None
    
    def get_pid(self) -> Optional[int]:
        """Get the process ID."""
        return self.process.pid if self.is_running() else None


class ProcessManager:
    """
    Manages Python application processes including starting, stopping, and monitoring.
    """
    
    def __init__(self):
        """Initialize the process manager."""
        self.processes: Dict[str, ProcessInfo] = {}
        self.output_callbacks: Dict[str, List[Callable[[str, bool], None]]] = {}
        self._monitor_thread = None
        self._stop_monitoring = False
        self._start_monitoring()
    
    def _start_monitoring(self) -> None:
        """Start the process monitoring thread."""
        if self._monitor_thread is None or not self._monitor_thread.is_alive():
            self._stop_monitoring = False
            self._monitor_thread = threading.Thread(target=self._monitor_processes, daemon=True)
            self._monitor_thread.start()
    
    def _monitor_processes(self) -> None:
        """Monitor running processes and capture their output."""
        while not self._stop_monitoring:
            for app_name, process_info in list(self.processes.items()):
                if not process_info.is_running():
                    # Process has terminated
                    self._handle_process_termination(app_name, process_info)
                else:
                    # Read output if available
                    self._read_process_output(app_name, process_info)
            
            time.sleep(0.1)  # Small delay to prevent excessive CPU usage
    
    def _read_process_output(self, app_name: str, process_info: ProcessInfo) -> None:
        """
        Read output from a process using non-blocking approach.
        
        Args:
            app_name: Name of the application
            process_info: Process information object
        """
        try:
            import select
            import fcntl
            import os
            
            # Set stdout and stderr to non-blocking
            if process_info.process.stdout:
                fd = process_info.process.stdout.fileno()
                fl = fcntl.fcntl(fd, fcntl.F_GETFL)
                fcntl.fcntl(fd, fcntl.F_SETFL, fl | os.O_NONBLOCK)
                
                try:
                    data = process_info.process.stdout.read()
                    if data:
                        lines = data.decode('utf-8', errors='replace').splitlines()
                        for line in lines:
                            if line.strip():
                                process_info.add_output_line(line, False)
                                self._notify_output_callbacks(app_name, line, False)
                except (BlockingIOError, IOError):
                    pass  # No data available
            
            # Set stderr to non-blocking
            if process_info.process.stderr:
                fd = process_info.process.stderr.fileno()
                fl = fcntl.fcntl(fd, fcntl.F_GETFL)
                fcntl.fcntl(fd, fcntl.F_SETFL, fl | os.O_NONBLOCK)
                
                try:
                    data = process_info.process.stderr.read()
                    if data:
                        lines = data.decode('utf-8', errors='replace').splitlines()
                        for line in lines:
                            if line.strip():
                                process_info.add_output_line(line, True)
                                self._notify_output_callbacks(app_name, line, True)
                except (BlockingIOError, IOError):
                    pass  # No data available
        
        except Exception as e:
            print(f"Error reading output for {app_name}: {e}")
    
    def _handle_process_termination(self, app_name: str, process_info: ProcessInfo) -> None:
        """
        Handle process termination.
        
        Args:
            app_name: Name of the application
            process_info: Process information object
        """
        try:
            # Read any remaining output before handling termination
            self._read_process_output(app_name, process_info)
            
            exit_code = process_info.process.poll()
            termination_msg = f"Process {app_name} terminated with exit code {exit_code}"
            process_info.add_output_line(termination_msg, exit_code != 0)
            self._notify_output_callbacks(app_name, termination_msg, exit_code != 0)
            
            print(f"Process {app_name} terminated with exit code {exit_code}")
            
            # Handle auto-restart
            if process_info.config.auto_restart and exit_code != 0:
                print(f"Auto-restarting {app_name}...")
                # Don't remove from processes yet, will be replaced by restart
                time.sleep(2)  # Wait before restarting
                success = self.start_app(process_info.config)
                if not success:
                    print(f"Failed to auto-restart {app_name}")
                    # Remove from active processes if restart failed
                    if app_name in self.processes:
                        del self.processes[app_name]
            else:
                # Remove from active processes
                if app_name in self.processes:
                    del self.processes[app_name]
        except Exception as e:
            print(f"Error handling termination for {app_name}: {e}")
            # Ensure cleanup
            if app_name in self.processes:
                del self.processes[app_name]
    
    def _notify_output_callbacks(self, app_name: str, line: str, is_error: bool) -> None:
        """
        Notify output callbacks about new output.
        
        Args:
            app_name: Name of the application
            line: Output line
            is_error: Whether this is an error line
        """
        if app_name in self.output_callbacks:
            for callback in self.output_callbacks[app_name]:
                try:
                    callback(line, is_error)
                except Exception as e:
                    print(f"Error in output callback for {app_name}: {e}")
    
    def start_app(self, config: AppConfig) -> bool:
        """
        Start a Python application.
        
        Args:
            config: Application configuration
            
        Returns:
            True if started successfully, False otherwise
        """
        if config.name in self.processes:
            if self.processes[config.name].is_running():
                print(f"Application {config.name} is already running")
                return False  # Already running
            else:
                # Remove dead process
                print(f"Removing dead process for {config.name}")
                del self.processes[config.name]
        
        try:
            # Prepare the command using active venv
            active_venv_path = getattr(config, "get_active_venv_path", lambda: config.venv_path)()
            python_executable = os.path.join(active_venv_path, 'bin', 'python')
            if not os.path.exists(python_executable):
                # Try Windows path
                python_executable = os.path.join(active_venv_path, 'Scripts', 'python.exe')
                if not os.path.exists(python_executable):
                    raise FileNotFoundError(f"Python executable not found in venv: {active_venv_path}")
            
            cmd = [python_executable, config.script_path]
            if config.args:
                cmd.extend(config.args.split())
            
            print(f"Starting {config.name} with command: {' '.join(cmd)}")
            
            # Prepare environment: merge global + active set if available
            env = os.environ.copy()
            effective_env = getattr(config, "get_effective_env_vars", lambda: config.env_vars)()
            env.update(effective_env)
            
            # Set working directory
            working_dir = config.working_dir if config.working_dir else os.path.dirname(config.script_path)
            print(f"Working directory for {config.name}: {working_dir}")
            
            # Validate paths before starting
            if not os.path.exists(config.script_path):
                raise FileNotFoundError(f"Script not found: {config.script_path}")
            if not os.path.exists(working_dir):
                raise FileNotFoundError(f"Working directory not found: {working_dir}")
            
            # Start the process
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                stdin=subprocess.PIPE,
                env=env,
                cwd=working_dir,
                bufsize=0,  # Unbuffered
                universal_newlines=False,
                preexec_fn=os.setsid  # Create new process group
            )
            
            # Store process information
            process_info = ProcessInfo(process, config)
            self.processes[config.name] = process_info
            
            print(f"Successfully started {config.name} with PID {process.pid}")
            
            # Add initial startup message
            startup_msg = f"Application {config.name} started with PID {process.pid}"
            process_info.add_output_line(startup_msg, False)
            self._notify_output_callbacks(config.name, startup_msg, False)
            
            return True
        
        except Exception as e:
            error_msg = f"Error starting {config.name}: {e}"
            print(error_msg)
            # If we have a process info, add error to its output
            if config.name in self.processes:
                self.processes[config.name].add_output_line(error_msg, True)
                self._notify_output_callbacks(config.name, error_msg, True)
            return False
    
    def stop_app(self, app_name: str, force: bool = False) -> bool:
        """
        Stop a running application.
        
        Args:
            app_name: Name of the application to stop
            force: Whether to force kill the process
            
        Returns:
            True if stopped successfully, False otherwise
        """
        if app_name not in self.processes:
            return False
        
        process_info = self.processes[app_name]
        if not process_info.is_running():
            del self.processes[app_name]
            return True
        
        try:
            if force:
                process_info.process.kill()
            else:
                process_info.process.terminate()
            
            # Wait for process to terminate
            try:
                process_info.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                # Force kill if it doesn't terminate gracefully
                process_info.process.kill()
                process_info.process.wait()
            
            del self.processes[app_name]
            return True
        
        except Exception as e:
            print(f"Error stopping {app_name}: {e}")
            return False
    
    def restart_app(self, config: AppConfig) -> bool:
        """
        Restart an application.
        
        Args:
            config: Application configuration
            
        Returns:
            True if restarted successfully, False otherwise
        """
        self.stop_app(config.name)
        time.sleep(1)  # Brief pause
        return self.start_app(config)
    
    def is_app_running(self, app_name: str) -> bool:
        """
        Check if an application is running.
        
        Args:
            app_name: Name of the application
            
        Returns:
            True if running, False otherwise
        """
        if app_name not in self.processes:
            return False
        return self.processes[app_name].is_running()
    
    def get_app_output(self, app_name: str, include_errors: bool = True) -> List[str]:
        """
        Get output lines for an application.
        
        Args:
            app_name: Name of the application
            include_errors: Whether to include error lines
            
        Returns:
            List of output lines
        """
        if app_name not in self.processes:
            return []
        return self.processes[app_name].get_output(include_errors)
    
    def get_app_status(self, app_name: str) -> Dict[str, any]:
        """
        Get detailed status information for an application.
        
        Args:
            app_name: Name of the application
            
        Returns:
            Dictionary containing status information
        """
        if app_name not in self.processes:
            return {'running': False, 'pid': None, 'uptime': 0}
        
        process_info = self.processes[app_name]
        uptime = time.time() - process_info.start_time if process_info.is_running() else 0
        
        return {
            'running': process_info.is_running(),
            'pid': process_info.get_pid(),
            'uptime': uptime,
            'start_time': process_info.start_time
        }
    
    def add_output_callback(self, app_name: str, callback: Callable[[str, bool], None]) -> None:
        """
        Add a callback for output notifications.
        
        Args:
            app_name: Name of the application
            callback: Callback function that receives (line, is_error)
        """
        if app_name not in self.output_callbacks:
            self.output_callbacks[app_name] = []
        self.output_callbacks[app_name].append(callback)
    
    def remove_output_callback(self, app_name: str, callback: Callable[[str, bool], None]) -> None:
        """
        Remove an output callback.
        
        Args:
            app_name: Name of the application
            callback: Callback function to remove
        """
        if app_name in self.output_callbacks:
            try:
                self.output_callbacks[app_name].remove(callback)
            except ValueError:
                pass
    
    def get_running_apps(self) -> List[str]:
        """
        Get list of currently running application names.
        
        Returns:
            List of application names
        """
        return [name for name, process_info in self.processes.items() if process_info.is_running()]
    
    def stop_all_apps(self) -> None:
        """Stop all running applications."""
        for app_name in list(self.processes.keys()):
            self.stop_app(app_name)
    
    def shutdown(self) -> None:
        """Shutdown the process manager."""
        self._stop_monitoring = True
        if self._monitor_thread and self._monitor_thread.is_alive():
            self._monitor_thread.join(timeout=2)
        self.stop_all_apps()
