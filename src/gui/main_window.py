"""
Main window for the Python Application Manager.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, Optional, Any
import threading
import time

from ..core.app_manager import AppManager
from ..models.app_config import AppConfig
from .app_config_dialog import AppConfigDialog
from .console_viewer import ConsoleViewer


class MainWindow:
    """
    Main window for the Python Application Manager GUI.
    """
    
    def __init__(self):
        """Initialize the main window."""
        self.root = tk.Tk()
        self.app_manager = AppManager()
        self.console_viewers: Dict[str, ConsoleViewer] = {}
        
        # Status update tracking
        self._last_status_update = 0
        self._status_update_interval = 2  # seconds
        
        self._setup_window()
        self._create_widgets()
        self._setup_callbacks()
        self._start_status_updates()
        
        # Load initial data
        self._refresh_app_list()
    
    def _setup_window(self) -> None:
        """Setup the main window properties."""
        self.root.title("Python Application Manager")
        self.root.geometry("1000x600")
        self.root.minsize(800, 500)
        
        # Configure window closing
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        
        # Configure styles
        style = ttk.Style()
        style.theme_use('clam')  # Use a modern theme
    
    def _create_widgets(self) -> None:
        """Create the main window widgets."""
        # Create main frame
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create toolbar
        self._create_toolbar(main_frame)
        
        # Create main content area
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        # Create application list
        self._create_app_list(content_frame)
        
        # Create status bar
        self._create_status_bar(main_frame)
    
    def _create_toolbar(self, parent: ttk.Frame) -> None:
        """Create the toolbar."""
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill=tk.X, pady=(0, 10))
        
        # Add application button
        ttk.Button(
            toolbar,
            text="Add Application",
            command=self._add_application
        ).pack(side=tk.LEFT, padx=(0, 5))
        
        # Edit application button
        self.edit_btn = ttk.Button(
            toolbar,
            text="Edit Application",
            command=self._edit_application,
            state=tk.DISABLED
        )
        self.edit_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # Remove application button
        self.remove_btn = ttk.Button(
            toolbar,
            text="Remove Application",
            command=self._remove_application,
            state=tk.DISABLED
        )
        self.remove_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # Separator
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        
        # Start button
        self.start_btn = ttk.Button(
            toolbar,
            text="Start",
            command=self._start_application,
            state=tk.DISABLED
        )
        self.start_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # Stop button
        self.stop_btn = ttk.Button(
            toolbar,
            text="Stop",
            command=self._stop_application,
            state=tk.DISABLED
        )
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # Restart button
        self.restart_btn = ttk.Button(
            toolbar,
            text="Restart",
            command=self._restart_application,
            state=tk.DISABLED
        )
        self.restart_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # Console button
        self.console_btn = ttk.Button(
            toolbar,
            text="View Console",
            command=self._view_console,
            state=tk.DISABLED
        )
        self.console_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # Refresh button
        ttk.Button(
            toolbar,
            text="Refresh",
            command=self._refresh_app_list
        ).pack(side=tk.RIGHT)
    
    def _create_app_list(self, parent: ttk.Frame) -> None:
        """Create the application list."""
        # Create frame for treeview and scrollbar
        list_frame = ttk.Frame(parent)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        # Define columns
        columns = ("Name", "Status", "PID", "Uptime", "Script Path", "Venv Path")
        
        # Create treeview
        self.app_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=15)
        
        # Configure columns
        self.app_tree.heading("Name", text="Application Name")
        self.app_tree.heading("Status", text="Status")
        self.app_tree.heading("PID", text="PID")
        self.app_tree.heading("Uptime", text="Uptime")
        self.app_tree.heading("Script Path", text="Script Path")
        self.app_tree.heading("Venv Path", text="Virtual Environment")
        
        # Configure column widths
        self.app_tree.column("Name", width=150, minwidth=100)
        self.app_tree.column("Status", width=80, minwidth=60)
        self.app_tree.column("PID", width=60, minwidth=50)
        self.app_tree.column("Uptime", width=80, minwidth=60)
        self.app_tree.column("Script Path", width=200, minwidth=150)
        self.app_tree.column("Venv Path", width=200, minwidth=150)
        
        # Create scrollbars
        v_scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.app_tree.yview)
        h_scrollbar = ttk.Scrollbar(list_frame, orient=tk.HORIZONTAL, command=self.app_tree.xview)
        
        self.app_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack widgets in correct order
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.app_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Bind selection event
        self.app_tree.bind("<<TreeviewSelect>>", self._on_app_selection)
        
        # Bind double-click event
        self.app_tree.bind("<Double-1>", self._on_app_double_click)
    
    def _create_status_bar(self, parent: ttk.Frame) -> None:
        """Create the status bar."""
        self.status_bar = ttk.Label(
            parent,
            text="Ready",
            relief=tk.SUNKEN,
            anchor=tk.W
        )
        self.status_bar.pack(fill=tk.X, pady=(10, 0))
    
    def _setup_callbacks(self) -> None:
        """Setup callbacks for the app manager."""
        self.app_manager.add_status_callback(self._on_status_change)
    
    def _start_status_updates(self) -> None:
        """Start the periodic status update thread."""
        def update_loop():
            while True:
                try:
                    current_time = time.time()
                    if current_time - self._last_status_update >= self._status_update_interval:
                        self.root.after(0, self._update_status_display)
                        self._last_status_update = current_time
                    
                    time.sleep(0.5)
                except Exception as e:
                    print(f"Error in status update loop: {e}")
        
        update_thread = threading.Thread(target=update_loop, daemon=True)
        update_thread.start()
    
    def _refresh_app_list(self) -> None:
        """Refresh the application list."""
        # Clear existing items
        for item in self.app_tree.get_children():
            self.app_tree.delete(item)
        
        # Get all configurations
        configs = self.app_manager.get_all_configs()
        
        # Add each application
        for config in configs:
            self._add_app_to_tree(config)
        
        # Update button states
        self._update_button_states()
        
        # Update status
        self._update_status(f"Loaded {len(configs)} applications")
    
    def _add_app_to_tree(self, config: AppConfig) -> None:
        """Add an application to the tree view."""
        status_info = self.app_manager.get_app_status(config.name)
        
        # Format status
        if status_info['running']:
            status = "Running"
            pid = str(status_info.get('pid', 'N/A'))
            uptime = self._format_uptime(status_info.get('uptime', 0))
        else:
            status = "Stopped"
            pid = ""
            uptime = ""
        
        # Resolve display venv path (active venv if supported)
        venv_display = getattr(config, "get_active_venv_path", lambda: config.venv_path)()

        # Add to tree
        self.app_tree.insert("", "end", values=(
            config.name,
            status,
            pid,
            uptime,
            config.script_path,
            venv_display
        ))
    
    def _format_uptime(self, uptime_seconds: float) -> str:
        """Format uptime in a human-readable format."""
        if uptime_seconds < 60:
            return f"{int(uptime_seconds)}s"
        elif uptime_seconds < 3600:
            minutes = int(uptime_seconds // 60)
            seconds = int(uptime_seconds % 60)
            return f"{minutes}m {seconds}s"
        else:
            hours = int(uptime_seconds // 3600)
            minutes = int((uptime_seconds % 3600) // 60)
            return f"{hours}h {minutes}m"
    
    def _update_status_display(self) -> None:
        """Update the status display for all applications."""
        for item in self.app_tree.get_children():
            values = list(self.app_tree.item(item, "values"))
            app_name = values[0]
            
            status_info = self.app_manager.get_app_status(app_name)
            
            if status_info['running']:
                values[1] = "Running"
                values[2] = str(status_info.get('pid', 'N/A'))
                values[3] = self._format_uptime(status_info.get('uptime', 0))
            else:
                values[1] = "Stopped"
                values[2] = ""
                values[3] = ""
            
            self.app_tree.item(item, values=values)
        
        # Update button states
        self._update_button_states()
    
    def _on_app_selection(self, event) -> None:
        """Handle application selection."""
        self._update_button_states()
    
    def _on_app_double_click(self, event) -> None:
        """Handle double-click on application."""
        selection = self.app_tree.selection()
        if selection:
            self._view_console()
    
    def _update_button_states(self) -> None:
        """Update the state of toolbar buttons based on selection."""
        selection = self.app_tree.selection()
        has_selection = bool(selection)
        
        if has_selection:
            item = selection[0]
            values = self.app_tree.item(item, "values")
            app_name = values[0]
            is_running = self.app_manager.is_app_running(app_name)
            
            # Enable/disable buttons based on state
            self.edit_btn.config(state=tk.NORMAL)
            self.remove_btn.config(state=tk.NORMAL)
            self.start_btn.config(state=tk.DISABLED if is_running else tk.NORMAL)
            self.stop_btn.config(state=tk.NORMAL if is_running else tk.DISABLED)
            self.restart_btn.config(state=tk.NORMAL if is_running else tk.DISABLED)
            self.console_btn.config(state=tk.NORMAL)
        else:
            # No selection - disable all app-specific buttons
            self.edit_btn.config(state=tk.DISABLED)
            self.remove_btn.config(state=tk.DISABLED)
            self.start_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.DISABLED)
            self.restart_btn.config(state=tk.DISABLED)
            self.console_btn.config(state=tk.DISABLED)
    
    def _get_selected_app_name(self) -> Optional[str]:
        """Get the name of the currently selected application."""
        selection = self.app_tree.selection()
        if not selection:
            return None
        
        item = selection[0]
        values = self.app_tree.item(item, "values")
        return values[0]
    
    def _add_application(self) -> None:
        """Add a new application."""
        dialog = AppConfigDialog(self.root)
        config = dialog.show()
        
        if config:
            if self.app_manager.add_app_config(config):
                self._refresh_app_list()
                self._update_status(f"Added application: {config.name}")
            else:
                messagebox.showerror("Error", f"Failed to add application '{config.name}'. Name might already exist.")
    
    def _edit_application(self) -> None:
        """Edit the selected application."""
        app_name = self._get_selected_app_name()
        if not app_name:
            return
        
        config = self.app_manager.get_app_config(app_name)
        if not config:
            messagebox.showerror("Error", f"Configuration for '{app_name}' not found.")
            return
        
        dialog = AppConfigDialog(self.root, config)
        new_config = dialog.show()
        
        if new_config:
            if self.app_manager.update_app_config(app_name, new_config):
                self._refresh_app_list()
                self._update_status(f"Updated application: {new_config.name}")
            else:
                messagebox.showerror("Error", f"Failed to update application '{new_config.name}'.")
    
    def _remove_application(self) -> None:
        """Remove the selected application."""
        app_name = self._get_selected_app_name()
        if not app_name:
            return
        
        if messagebox.askyesno("Confirm Removal", f"Remove application '{app_name}'?\n\nThis will stop the application if it's running."):
            if self.app_manager.remove_app_config(app_name):
                # Close console viewer if open
                if app_name in self.console_viewers:
                    self.console_viewers[app_name].hide()
                    del self.console_viewers[app_name]
                
                self._refresh_app_list()
                self._update_status(f"Removed application: {app_name}")
            else:
                messagebox.showerror("Error", f"Failed to remove application '{app_name}'.")
    
    def _start_application(self) -> None:
        """Start the selected application."""
        app_name = self._get_selected_app_name()
        if not app_name:
            return
        
        if self.app_manager.start_app(app_name):
            self._update_status(f"Started application: {app_name}")
        else:
            messagebox.showerror("Error", f"Failed to start application '{app_name}'. Check paths and configuration.")
    
    def _stop_application(self) -> None:
        """Stop the selected application."""
        app_name = self._get_selected_app_name()
        if not app_name:
            return
        
        if self.app_manager.stop_app(app_name):
            self._update_status(f"Stopped application: {app_name}")
        else:
            messagebox.showerror("Error", f"Failed to stop application '{app_name}'.")
    
    def _restart_application(self) -> None:
        """Restart the selected application."""
        app_name = self._get_selected_app_name()
        if not app_name:
            return
        
        if self.app_manager.restart_app(app_name):
            self._update_status(f"Restarted application: {app_name}")
        else:
            messagebox.showerror("Error", f"Failed to restart application '{app_name}'.")
    
    def _view_console(self) -> None:
        """View console output for the selected application."""
        app_name = self._get_selected_app_name()
        if not app_name:
            return
        
        # Create or show console viewer
        if app_name not in self.console_viewers:
            def get_output():
                return self.app_manager.get_app_output(app_name)
            
            self.console_viewers[app_name] = ConsoleViewer(self.root, app_name, get_output)
            
            # Add output callback for real-time updates
            def output_callback(line: str, is_error: bool):
                if app_name in self.console_viewers:
                    self.console_viewers[app_name].add_output_line(line, is_error)
            
            self.app_manager.add_output_callback(app_name, output_callback)
        
        self.console_viewers[app_name].show()
    
    def _on_status_change(self, app_name: str, status: Dict[str, Any]) -> None:
        """Handle status change notifications."""
        # This will be handled by the periodic update thread
        pass
    
    def _update_status(self, message: str) -> None:
        """Update the status bar message."""
        self.status_bar.config(text=message)
        
        # Clear status after 5 seconds
        def clear_status():
            if self.status_bar.cget("text") == message:
                self.status_bar.config(text="Ready")
        
        self.root.after(5000, clear_status)
    
    def _on_closing(self) -> None:
        """Handle window closing."""
        # Close all console viewers
        for viewer in list(self.console_viewers.values()):
            viewer.hide()
        
        # Shutdown app manager
        self.app_manager.shutdown()
        
        # Destroy window
        self.root.destroy()
    
    def run(self) -> None:
        """Run the main window."""
        self.root.mainloop()
