"""
Dialog for configuring application settings.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Optional, Dict, Any, List
import os

from ..models.app_config import AppConfig, VenvConfig, EnvVarSet


class AppConfigDialog:
    """
    Dialog for creating and editing application configurations.
    """
    
    def __init__(self, parent: tk.Tk, config: Optional[AppConfig] = None):
        """
        Initialize the configuration dialog.
        
        Args:
            parent: Parent window
            config: Existing configuration to edit (None for new config)
        """
        self.parent = parent
        self.config = config
        self.result: Optional[AppConfig] = None
        self.dialog: Optional[tk.Toplevel] = None
        
        # Variables for form fields
        self.name_var = tk.StringVar()
        self.script_path_var = tk.StringVar()
        self.venv_path_var = tk.StringVar()
        self.working_dir_var = tk.StringVar()
        self.args_var = tk.StringVar()
        self.auto_restart_var = tk.BooleanVar()
        
        # Environment variables (for currently active set)
        self.env_vars: Dict[str, str] = {}
        # New advanced config structures
        self.venv_configs: List[VenvConfig] = []
        self.env_var_sets: List[EnvVarSet] = []
        self.global_env_vars: Dict[str, str] = {}
        
        if config:
            self._load_config_data()
    
    def _load_config_data(self) -> None:
        """Load data from existing configuration."""
        if not self.config:
            return
        
        self.name_var.set(self.config.name)
        self.script_path_var.set(self.config.script_path)
        # Active venv path (supports newer model)
        try:
            self.venv_path_var.set(self.config.get_active_venv_path())
        except Exception:
            self.venv_path_var.set(self.config.venv_path)
        self.working_dir_var.set(self.config.working_dir or "")
        self.args_var.set(self.config.args)
        self.auto_restart_var.set(self.config.auto_restart)
        # Load advanced structures with fallback/migration handled by model
        try:
            self.venv_configs = [VenvConfig(v.name, v.path, v.is_active) for v in self.config.venv_configs]
        except Exception:
            self.venv_configs = [VenvConfig(name="Default", path=self.venv_path_var.get(), is_active=True)]

        try:
            self.env_var_sets = [EnvVarSet(s.name, dict(s.variables), s.is_active) for s in self.config.env_var_sets]
        except Exception:
            self.env_var_sets = [EnvVarSet(name="Default", variables=self.config.env_vars.copy(), is_active=True)]

        try:
            self.global_env_vars = dict(self.config.global_env_vars)
        except Exception:
            self.global_env_vars = {}

        # Current env_vars mirror active set for inline editing
        active_set = next((s for s in self.env_var_sets if s.is_active), self.env_var_sets[0] if self.env_var_sets else EnvVarSet("Default", {}, True))
        self.env_vars = dict(active_set.variables)
    
    def show(self) -> Optional[AppConfig]:
        """
        Show the dialog and return the configuration result.
        
        Returns:
            AppConfig object if OK was clicked, None if cancelled
        """
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Application Configuration" if not self.config else f"Edit {self.config.name}")
        self.dialog.geometry("900x500")
        self.dialog.resizable(True, True)
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # Center the dialog
        self.dialog.geometry("+%d+%d" % (
            self.parent.winfo_rootx() + 50,
            self.parent.winfo_rooty() + 50
        ))
        
        self._create_widgets()
        
        # Wait for dialog to close
        self.dialog.wait_window()
        
        return self.result
    
    def _create_widgets(self) -> None:
        """Create the dialog widgets."""
        if not self.dialog:
            return
        
        # Create notebook for tabs
        notebook = ttk.Notebook(self.dialog)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Basic configuration tab
        basic_frame = ttk.Frame(notebook)
        notebook.add(basic_frame, text="Basic")
        self._create_basic_tab(basic_frame)
        
        # Advanced configuration tab
        advanced_frame = ttk.Frame(notebook)
        notebook.add(advanced_frame, text="Advanced")
        self._create_advanced_tab(advanced_frame)
        
        # Environment variables tab
        env_frame = ttk.Frame(notebook)
        notebook.add(env_frame, text="Environment")
        self._create_env_tab(env_frame)
        
        # Button frame
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        # Buttons
        ttk.Button(
            button_frame,
            text="Cancel",
            command=self._cancel
        ).pack(side=tk.RIGHT, padx=(5, 0))
        
        ttk.Button(
            button_frame,
            text="OK",
            command=self._ok
        ).pack(side=tk.RIGHT)
        
        # Validation button
        ttk.Button(
            button_frame,
            text="Validate Paths",
            command=self._validate_paths
        ).pack(side=tk.LEFT)
    
    def _create_basic_tab(self, parent: ttk.Frame) -> None:
        """Create the basic configuration tab."""
        # Create scrollable frame
        canvas = tk.Canvas(parent)
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Application name
        ttk.Label(scrollable_frame, text="Application Name:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        name_entry = ttk.Entry(scrollable_frame, textvariable=self.name_var, width=50)
        name_entry.grid(row=0, column=1, columnspan=2, sticky="ew", padx=5, pady=5)
        
        # Script path
        ttk.Label(scrollable_frame, text="Script Path:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        script_entry = ttk.Entry(scrollable_frame, textvariable=self.script_path_var, width=40)
        script_entry.grid(row=1, column=1, sticky="ew", padx=5, pady=5)
        ttk.Button(
            scrollable_frame,
            text="Browse",
            command=self._browse_script
        ).grid(row=1, column=2, padx=5, pady=5)
        
        # Virtual environment path
        ttk.Label(scrollable_frame, text="Virtual Environment Path:").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        venv_entry = ttk.Entry(scrollable_frame, textvariable=self.venv_path_var, width=40)
        venv_entry.grid(row=2, column=1, sticky="ew", padx=5, pady=5)
        ttk.Button(
            scrollable_frame,
            text="Browse",
            command=self._browse_venv
        ).grid(row=2, column=2, padx=5, pady=5)

        # Manage multiple virtual environments
        ttk.Button(
            scrollable_frame,
            text="Manage Venvs",
            command=self._manage_venvs
        ).grid(row=2, column=3, padx=5, pady=5)
        
        # Working directory
        ttk.Label(scrollable_frame, text="Working Directory (optional):").grid(row=3, column=0, sticky="w", padx=5, pady=5)
        working_entry = ttk.Entry(scrollable_frame, textvariable=self.working_dir_var, width=40)
        working_entry.grid(row=3, column=1, sticky="ew", padx=5, pady=5)
        ttk.Button(
            scrollable_frame,
            text="Browse",
            command=self._browse_working_dir
        ).grid(row=3, column=2, padx=5, pady=5)
        
        # Command line arguments
        ttk.Label(scrollable_frame, text="Command Line Arguments:").grid(row=4, column=0, sticky="w", padx=5, pady=5)
        args_entry = ttk.Entry(scrollable_frame, textvariable=self.args_var, width=50)
        args_entry.grid(row=4, column=1, columnspan=2, sticky="ew", padx=5, pady=5)
        
        # Configure column weights
        scrollable_frame.columnconfigure(1, weight=1)
    
    def _create_advanced_tab(self, parent: ttk.Frame) -> None:
        """Create the advanced configuration tab."""
        # Auto-restart option
        ttk.Checkbutton(
            parent,
            text="Auto-restart on crash",
            variable=self.auto_restart_var
        ).pack(anchor="w", padx=10, pady=10)
        
        # Help text
        help_text = tk.Text(parent, height=10, wrap=tk.WORD)
        help_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        help_content = """
Advanced Configuration Help:

Auto-restart on crash:
- When enabled, the application will automatically restart if it exits with a non-zero exit code
- Useful for services that should always be running
- There's a 2-second delay before restarting to prevent rapid restart loops

Working Directory:
- If not specified, the directory containing the script will be used
- This affects relative paths used by your application
- Environment variables and file operations will be relative to this directory

Command Line Arguments:
- Space-separated arguments to pass to your Python script
- Example: --port 8080 --debug
- Arguments are parsed by splitting on spaces (no complex quoting supported)
        """
        
        help_text.insert(tk.END, help_content.strip())
        help_text.config(state=tk.DISABLED)
    
    def _create_env_tab(self, parent: ttk.Frame) -> None:
        """Create the environment variables tab."""
        # Instructions
        ttk.Label(
            parent,
            text="Environment Variables (key=value pairs):"
        ).pack(anchor="w", padx=10, pady=(10, 5))
        
        # Frame for environment variables
        env_frame = ttk.Frame(parent)
        env_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Treeview for environment variables
        columns = ("Key", "Value")
        self.env_tree = ttk.Treeview(env_frame, columns=columns, show="headings", height=10)
        
        for col in columns:
            self.env_tree.heading(col, text=col)
            self.env_tree.column(col, width=200)
        
        # Scrollbar for treeview
        env_scrollbar = ttk.Scrollbar(env_frame, orient="vertical", command=self.env_tree.yview)
        self.env_tree.configure(yscrollcommand=env_scrollbar.set)
        
        self.env_tree.pack(side="left", fill="both", expand=True)
        env_scrollbar.pack(side="right", fill="y")
        
        # Buttons for environment variables
        env_button_frame = ttk.Frame(parent)
        env_button_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(
            env_button_frame,
            text="Add",
            command=self._add_env_var
        ).pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(
            env_button_frame,
            text="Edit",
            command=self._edit_env_var
        ).pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(
            env_button_frame,
            text="Remove",
            command=self._remove_env_var
        ).pack(side=tk.LEFT)

        # Manage sets and global vars
        ttk.Button(
            env_button_frame,
            text="Manage Sets",
            command=self._manage_env_sets
        ).pack(side=tk.RIGHT)

        ttk.Button(
            env_button_frame,
            text="Global Vars",
            command=self._manage_global_vars
        ).pack(side=tk.RIGHT, padx=(0, 5))
        
        # Load existing environment variables
        self._refresh_env_tree()
    
    def _refresh_env_tree(self) -> None:
        """Refresh the environment variables tree."""
        # Clear existing items
        for item in self.env_tree.get_children():
            self.env_tree.delete(item)
        
        # Add environment variables
        for key, value in self.env_vars.items():
            self.env_tree.insert("", "end", values=(key, value))
    
    def _add_env_var(self) -> None:
        """Add a new environment variable."""
        result = self._show_env_var_dialog()
        if result:
            key, value = result
            if key in self.env_vars:
                messagebox.showwarning("Warning", f"Environment variable '{key}' already exists. Use Edit to modify it.", parent=self.dialog)
            else:
                self.env_vars[key] = value
                self._refresh_env_tree()
                # Sync into active set
                self._sync_active_set_from_env_vars()
    
    def _edit_env_var(self) -> None:
        """Edit the selected environment variable."""
        selection = self.env_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select an environment variable to edit.", parent=self.dialog)
            return
        
        item = selection[0]
        values = self.env_tree.item(item, "values")
        old_key, old_value = values
        
        result = self._show_env_var_dialog(old_key, old_value)
        if result:
            new_key, new_value = result
            
            # Remove old key if it changed
            if old_key != new_key:
                del self.env_vars[old_key]
            
            self.env_vars[new_key] = new_value
            self._refresh_env_tree()
            self._sync_active_set_from_env_vars()
    
    def _remove_env_var(self) -> None:
        """Remove the selected environment variable."""
        selection = self.env_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select an environment variable to remove.", parent=self.dialog)
            return
        
        item = selection[0]
        values = self.env_tree.item(item, "values")
        key = values[0]
        
        if messagebox.askyesno("Confirm", f"Remove environment variable '{key}'?", parent=self.dialog):
            del self.env_vars[key]
            self._refresh_env_tree()
            self._sync_active_set_from_env_vars()
    
    def _show_env_var_dialog(self, key: str = "", value: str = "") -> Optional[tuple]:
        """
        Show dialog for adding/editing environment variable.
        
        Args:
            key: Initial key value
            value: Initial value
            
        Returns:
            Tuple of (key, value) if OK, None if cancelled
        """
        dialog = tk.Toplevel(self.dialog)
        dialog.title("Environment Variable")
        dialog.geometry("400x150")
        dialog.transient(self.dialog)
        dialog.grab_set()
        
        result = None
        
        # Variables
        key_var = tk.StringVar(value=key)
        value_var = tk.StringVar(value=value)
        
        # Widgets
        ttk.Label(dialog, text="Key:").grid(row=0, column=0, sticky="w", padx=10, pady=5)
        key_entry = ttk.Entry(dialog, textvariable=key_var, width=30)
        key_entry.grid(row=0, column=1, sticky="ew", padx=10, pady=5)
        
        ttk.Label(dialog, text="Value:").grid(row=1, column=0, sticky="w", padx=10, pady=5)
        value_entry = ttk.Entry(dialog, textvariable=value_var, width=30)
        value_entry.grid(row=1, column=1, sticky="ew", padx=10, pady=5)
        
        button_frame = ttk.Frame(dialog)
        button_frame.grid(row=2, column=0, columnspan=2, pady=10)
        
        def ok_clicked():
            nonlocal result
            k = key_var.get().strip()
            v = value_var.get()
            if k:
                result = (k, v)
                dialog.destroy()
            else:
                messagebox.showwarning("Warning", "Key cannot be empty.", parent=dialog)
        
        def cancel_clicked():
            dialog.destroy()
        
        ttk.Button(button_frame, text="OK", command=ok_clicked).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=cancel_clicked).pack(side=tk.LEFT, padx=5)
        
        dialog.columnconfigure(1, weight=1)
        key_entry.focus()
        
        dialog.wait_window()
        return result
    
    def _browse_script(self) -> None:
        """Browse for script file."""
        filename = filedialog.askopenfilename(
            title="Select Python Script",
            filetypes=[("Python files", "*.py"), ("All files", "*.*")]
        , parent=self.dialog)
        if filename:
            self.script_path_var.set(filename)
    
    def _browse_venv(self) -> None:
        """Browse for virtual environment directory."""
        dirname = filedialog.askdirectory(
            title="Select Virtual Environment Directory",
            parent=self.dialog
        )
        if dirname:
            self.venv_path_var.set(dirname)
            # If we have a single default venv config, update it for convenience
            if self.venv_configs:
                active = next((v for v in self.venv_configs if v.is_active), self.venv_configs[0])
                active.path = dirname
    
    def _browse_working_dir(self) -> None:
        """Browse for working directory."""
        dirname = filedialog.askdirectory(
            title="Select Working Directory",
            parent=self.dialog
        )
        if dirname:
            self.working_dir_var.set(dirname)
    
    def _validate_paths(self) -> None:
        """Validate the entered paths."""
        errors = []
        
        script_path = self.script_path_var.get().strip()
        if script_path and not os.path.exists(script_path):
            errors.append(f"Script path does not exist: {script_path}")
        
        venv_path = self.venv_path_var.get().strip()
        if venv_path:
            if not os.path.exists(venv_path):
                errors.append(f"Virtual environment path does not exist: {venv_path}")
            else:
                # Check for Python executable
                python_exe = os.path.join(venv_path, 'bin', 'python')
                if not os.path.exists(python_exe):
                    python_exe = os.path.join(venv_path, 'Scripts', 'python.exe')
                    if not os.path.exists(python_exe):
                        errors.append(f"Python executable not found in virtual environment: {venv_path}")
        
        working_dir = self.working_dir_var.get().strip()
        if working_dir and not os.path.exists(working_dir):
            errors.append(f"Working directory does not exist: {working_dir}")
        
        if errors:
            messagebox.showerror("Validation Errors", "\n".join(errors), parent=self.dialog)
        else:
            messagebox.showinfo("Validation", "All paths are valid!", parent=self.dialog)
    
    def _ok(self) -> None:
        """Handle OK button click."""
        # Validate required fields
        name = self.name_var.get().strip()
        script_path = self.script_path_var.get().strip()
        venv_path = self.venv_path_var.get().strip()
        
        if not name:
            messagebox.showerror("Error", "Application name is required.", parent=self.dialog)
            return
        
        if not script_path:
            messagebox.showerror("Error", "Script path is required.", parent=self.dialog)
            return
        
        if not venv_path:
            messagebox.showerror("Error", "Virtual environment path is required.", parent=self.dialog)
            return

        # Ensure there is an active venv config reflecting the selected path
        if not self.venv_configs:
            self.venv_configs = [VenvConfig(name="Default", path=venv_path, is_active=True)]
        else:
            active = next((v for v in self.venv_configs if v.is_active), None)
            if active is None:
                self.venv_configs[0].is_active = True
                active = self.venv_configs[0]
            # Keep active path in sync with the chosen path
            active.path = venv_path

        # Ensure we have at least one env var set and sync current edits to active set
        if not self.env_var_sets:
            self.env_var_sets = [EnvVarSet(name="Default", variables=dict(self.env_vars), is_active=True)]
        else:
            self._sync_active_set_from_env_vars()
        
        # Create configuration
        self.result = AppConfig(
            name=name,
            script_path=script_path,
            venv_path=venv_path,
            working_dir=self.working_dir_var.get().strip() or None,
            args=self.args_var.get().strip(),
            env_vars={},  # legacy field will be derived from sets/global on save
            auto_restart=self.auto_restart_var.get(),
            venv_configs=self.venv_configs,
            global_env_vars=self.global_env_vars,
            env_var_sets=self.env_var_sets,
        )
        
        self.dialog.destroy()

    # ---------- Helpers for advanced management ----------
    def _sync_active_set_from_env_vars(self) -> None:
        """Write current env_vars into the active EnvVarSet."""
        if not self.env_var_sets:
            self.env_var_sets = [EnvVarSet(name="Default", variables=dict(self.env_vars), is_active=True)]
            return
        active = next((s for s in self.env_var_sets if s.is_active), self.env_var_sets[0])
        active.variables = dict(self.env_vars)

    def _manage_venvs(self) -> None:
        """Open a dialog to manage multiple virtual environments."""
        dlg = tk.Toplevel(self.dialog)
        dlg.title("Manage Virtual Environments")
        dlg.geometry("600x300")
        dlg.transient(self.dialog)
        dlg.grab_set()

        columns = ("Active", "Name", "Path")
        tree = ttk.Treeview(dlg, columns=columns, show="headings", height=8)
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=150 if col != "Path" else 350)
        tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        def refresh():
            for i in tree.get_children():
                tree.delete(i)
            for v in self.venv_configs:
                tree.insert("", "end", values=("✓" if v.is_active else "", v.name, v.path))

        def add():
            name = self._prompt_text("New Venv", "Enter venv name:")
            if not name:
                return
            path = filedialog.askdirectory(title="Select Venv Directory", parent=dlg)
            if not path:
                return
            self.venv_configs.append(VenvConfig(name=name, path=path, is_active=False))
            refresh()

        def edit():
            sel = tree.selection()
            if not sel:
                return
            item = sel[0]
            _, name, path = tree.item(item, "values")
            new_name = self._prompt_text("Rename Venv", "Enter new name:", initial=name) or name
            new_path = filedialog.askdirectory(title="Select Venv Directory", parent=dlg) or path
            # Update
            v = next((x for x in self.venv_configs if x.name == name and x.path == path), None)
            if v:
                v.name = new_name
                v.path = new_path
            refresh()

        def remove():
            sel = tree.selection()
            if not sel:
                return
            item = sel[0]
            active, name, path = tree.item(item, "values")
            if active:
                # prevent removing active; require switching first
                messagebox.showwarning("Warning", "Please set another venv active before removing this one.", parent=dlg)
                return
            self.venv_configs = [v for v in self.venv_configs if not (v.name == name and v.path == path)]
            refresh()

        def set_active():
            sel = tree.selection()
            if not sel:
                return
            item = sel[0]
            _, name, path = tree.item(item, "values")
            for v in self.venv_configs:
                v.is_active = (v.name == name and v.path == path)
            # Update main entry to reflect active
            active = next((v for v in self.venv_configs if v.is_active), None)
            if active:
                self.venv_path_var.set(active.path)
            refresh()

        btns = ttk.Frame(dlg)
        btns.pack(fill=tk.X, padx=10, pady=(0,10))
        ttk.Button(btns, text="Add", command=add).pack(side=tk.LEFT, padx=5)
        ttk.Button(btns, text="Edit", command=edit).pack(side=tk.LEFT, padx=5)
        ttk.Button(btns, text="Remove", command=remove).pack(side=tk.LEFT, padx=5)
        ttk.Button(btns, text="Set Active", command=set_active).pack(side=tk.LEFT, padx=5)
        ttk.Button(btns, text="Close", command=dlg.destroy).pack(side=tk.RIGHT)

        refresh()

    def _manage_env_sets(self) -> None:
        """Open a dialog to manage variable sets and choose the active one."""
        dlg = tk.Toplevel(self.dialog)
        dlg.title("Manage Variable Sets")
        dlg.geometry("500x300")
        dlg.transient(self.dialog)
        dlg.grab_set()

        columns = ("Active", "Name")
        tree = ttk.Treeview(dlg, columns=columns, show="headings", height=10)
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=100 if col == "Active" else 300)
        tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        def refresh():
            for i in tree.get_children():
                tree.delete(i)
            for s in self.env_var_sets:
                tree.insert("", "end", values=("✓" if s.is_active else "", s.name))

        def add():
            name = self._prompt_text("New Set", "Enter set name:")
            if not name:
                return
            if any(s.name == name for s in self.env_var_sets):
                messagebox.showwarning("Warning", f"Set '{name}' already exists.", parent=dlg)
                return
            self.env_var_sets.append(EnvVarSet(name=name, variables={}, is_active=False))
            refresh()

        def rename():
            sel = tree.selection()
            if not sel:
                return
            item = sel[0]
            _, name = tree.item(item, "values")
            new_name = self._prompt_text("Rename Set", "Enter new name:", initial=name)
            if not new_name or new_name == name:
                return
            if any(s.name == new_name for s in self.env_var_sets):
                messagebox.showwarning("Warning", f"Set '{new_name}' already exists.", parent=dlg)
                return
            for s in self.env_var_sets:
                if s.name == name:
                    s.name = new_name
                    break
            refresh()

        def remove():
            sel = tree.selection()
            if not sel:
                return
            item = sel[0]
            active, name = tree.item(item, "values")
            if len(self.env_var_sets) <= 1:
                messagebox.showwarning("Warning", "At least one set is required.", parent=dlg)
                return
            if active:
                messagebox.showwarning("Warning", "Please activate another set before removing this one.", parent=dlg)
                return
            self.env_var_sets = [s for s in self.env_var_sets if s.name != name]
            refresh()

        def set_active():
            sel = tree.selection()
            if not sel:
                return
            item = sel[0]
            _, name = tree.item(item, "values")
            for s in self.env_var_sets:
                s.is_active = (s.name == name)
            # Update current editing dict and refresh env vars UI
            active = next((s for s in self.env_var_sets if s.is_active), None)
            if active is not None:
                self.env_vars = dict(active.variables)
                self._refresh_env_tree()
            refresh()

        def edit_variables():
            sel = tree.selection()
            if not sel:
                return
            item = sel[0]
            _, name = tree.item(item, "values")
            env_set = next((s for s in self.env_var_sets if s.name == name), None)
            if env_set is None:
                return
            # Open a simple editor using the existing env var dialog repeatedly
            self._edit_env_set_variables(env_set)
            # If edited set is active, mirror to inline editor
            if env_set.is_active:
                self.env_vars = dict(env_set.variables)
                self._refresh_env_tree()

        btns = ttk.Frame(dlg)
        btns.pack(fill=tk.X, padx=10, pady=(0,10))
        ttk.Button(btns, text="Add", command=add).pack(side=tk.LEFT, padx=5)
        ttk.Button(btns, text="Rename", command=rename).pack(side=tk.LEFT, padx=5)
        ttk.Button(btns, text="Remove", command=remove).pack(side=tk.LEFT, padx=5)
        ttk.Button(btns, text="Set Active", command=set_active).pack(side=tk.LEFT, padx=5)
        ttk.Button(btns, text="Edit Variables", command=edit_variables).pack(side=tk.LEFT, padx=5)
        ttk.Button(btns, text="Close", command=dlg.destroy).pack(side=tk.RIGHT)

        refresh()

    def _edit_env_set_variables(self, env_set: EnvVarSet) -> None:
        """Open a simple in-place editor for a specific set's variables."""
        dlg = tk.Toplevel(self.dialog)
        dlg.title(f"Edit Variables - {env_set.name}")
        dlg.geometry("500x300")
        dlg.transient(self.dialog)
        dlg.grab_set()

        columns = ("Key", "Value")
        tree = ttk.Treeview(dlg, columns=columns, show="headings", height=10)
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=200)
        tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        def refresh():
            for i in tree.get_children():
                tree.delete(i)
            for k, v in env_set.variables.items():
                tree.insert("", "end", values=(k, v))

        def add():
            rv = self._show_env_var_dialog()
            if rv:
                k, v = rv
                if k in env_set.variables:
                    messagebox.showwarning("Warning", f"Variable '{k}' already exists.", parent=dlg)
                else:
                    env_set.variables[k] = v
                    refresh()

        def edit():
            sel = tree.selection()
            if not sel:
                return
            item = sel[0]
            key, val = tree.item(item, "values")
            rv = self._show_env_var_dialog(key, val)
            if rv:
                new_k, new_v = rv
                if new_k != key:
                    env_set.variables.pop(key, None)
                env_set.variables[new_k] = new_v
                refresh()

        def remove():
            sel = tree.selection()
            if not sel:
                return
            item = sel[0]
            key, _ = tree.item(item, "values")
            if messagebox.askyesno("Confirm", f"Remove variable '{key}'?", parent=dlg):
                env_set.variables.pop(key, None)
                refresh()

        btns = ttk.Frame(dlg)
        btns.pack(fill=tk.X, padx=10, pady=(0,10))
        ttk.Button(btns, text="Add", command=add).pack(side=tk.LEFT, padx=5)
        ttk.Button(btns, text="Edit", command=edit).pack(side=tk.LEFT, padx=5)
        ttk.Button(btns, text="Remove", command=remove).pack(side=tk.LEFT, padx=5)
        ttk.Button(btns, text="Close", command=dlg.destroy).pack(side=tk.RIGHT)

        refresh()

    def _manage_global_vars(self) -> None:
        """Open a dialog to manage global environment variables."""
        dlg = tk.Toplevel(self.dialog)
        dlg.title("Global Environment Variables")
        dlg.geometry("500x300")
        dlg.transient(self.dialog)
        dlg.grab_set()

        columns = ("Key", "Value")
        tree = ttk.Treeview(dlg, columns=columns, show="headings", height=10)
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=200)
        tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        def refresh():
            for i in tree.get_children():
                tree.delete(i)
            for k, v in self.global_env_vars.items():
                tree.insert("", "end", values=(k, v))

        def add():
            rv = self._show_env_var_dialog()
            if rv:
                k, v = rv
                if k in self.global_env_vars:
                    messagebox.showwarning("Warning", f"Global var '{k}' already exists.", parent=dlg)
                else:
                    self.global_env_vars[k] = v
                    refresh()

        def edit():
            sel = tree.selection()
            if not sel:
                return
            item = sel[0]
            key, val = tree.item(item, "values")
            rv = self._show_env_var_dialog(key, val)
            if rv:
                new_k, new_v = rv
                if new_k != key:
                    self.global_env_vars.pop(key, None)
                self.global_env_vars[new_k] = new_v
                refresh()

        def remove():
            sel = tree.selection()
            if not sel:
                return
            item = sel[0]
            key, _ = tree.item(item, "values")
            if messagebox.askyesno("Confirm", f"Remove global var '{key}'?", parent=dlg):
                self.global_env_vars.pop(key, None)
                refresh()

        btns = ttk.Frame(dlg)
        btns.pack(fill=tk.X, padx=10, pady=(0,10))
        ttk.Button(btns, text="Add", command=add).pack(side=tk.LEFT, padx=5)
        ttk.Button(btns, text="Edit", command=edit).pack(side=tk.LEFT, padx=5)
        ttk.Button(btns, text="Remove", command=remove).pack(side=tk.LEFT, padx=5)
        ttk.Button(btns, text="Close", command=dlg.destroy).pack(side=tk.RIGHT)

        refresh()

    def _prompt_text(self, title: str, prompt: str, initial: str = "") -> Optional[str]:
        """Simple prompt for a single line of text."""
        dlg = tk.Toplevel(self.dialog)
        dlg.title(title)
        dlg.geometry("400x130")
        dlg.transient(self.dialog)
        dlg.grab_set()
        ttk.Label(dlg, text=prompt).pack(anchor="w", padx=10, pady=(10, 5))
        var = tk.StringVar(value=initial)
        entry = ttk.Entry(dlg, textvariable=var)
        entry.pack(fill=tk.X, padx=10)
        res = {"value": None}

        def ok():
            res["value"] = var.get().strip()
            dlg.destroy()

        def cancel():
            dlg.destroy()

        btns = ttk.Frame(dlg)
        btns.pack(fill=tk.X, padx=10, pady=10)
        ttk.Button(btns, text="OK", command=ok).pack(side=tk.LEFT, padx=5)
        ttk.Button(btns, text="Cancel", command=cancel).pack(side=tk.LEFT, padx=5)
        entry.focus()
        dlg.wait_window()
        return res["value"]
    
    def _cancel(self) -> None:
        """Handle Cancel button click."""
        self.result = None
        self.dialog.destroy()
