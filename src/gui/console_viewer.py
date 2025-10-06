"""
Console viewer window for displaying application output.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext
from typing import List, Callable, Optional
import threading


class ConsoleViewer:
    """
    A window for viewing console output from applications.
    """
    
    def __init__(self, parent: tk.Tk, app_name: str, get_output_callback: Callable[[], List[str]]):
        """
        Initialize the console viewer.
        
        Args:
            parent: Parent window
            app_name: Name of the application
            get_output_callback: Callback to get current output lines
        """
        self.parent = parent
        self.app_name = app_name
        self.get_output_callback = get_output_callback
        self.window: Optional[tk.Toplevel] = None
        self.text_widget: Optional[scrolledtext.ScrolledText] = None
        self.auto_scroll = True
        self.is_visible = False
        self._update_thread: Optional[threading.Thread] = None
        self._stop_updating = False
    
    def show(self) -> None:
        """Show the console viewer window."""
        if self.window is not None:
            self.window.lift()
            self.window.focus()
            return
        
        self.window = tk.Toplevel(self.parent)
        self.window.title(f"Console Output - {self.app_name}")
        self.window.geometry("800x600")
        self.window.protocol("WM_DELETE_WINDOW", self.hide)
        
        self._create_widgets()
        self._start_updating()
        self.is_visible = True
    
    def hide(self) -> None:
        """Hide the console viewer window."""
        if self.window is not None:
            self._stop_updating = True
            if self._update_thread and self._update_thread.is_alive():
                self._update_thread.join(timeout=1)
            
            self.window.destroy()
            self.window = None
            self.text_widget = None
            self.is_visible = False
    
    def _create_widgets(self) -> None:
        """Create the GUI widgets."""
        if not self.window:
            return
        
        # Create main frame
        main_frame = ttk.Frame(self.window)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Create toolbar
        toolbar = ttk.Frame(main_frame)
        toolbar.pack(fill=tk.X, pady=(0, 5))
        
        # Auto-scroll checkbox
        self.auto_scroll_var = tk.BooleanVar(value=self.auto_scroll)
        auto_scroll_cb = ttk.Checkbutton(
            toolbar,
            text="Auto-scroll",
            variable=self.auto_scroll_var,
            command=self._toggle_auto_scroll
        )
        auto_scroll_cb.pack(side=tk.LEFT)
        
        # Clear button
        clear_btn = ttk.Button(
            toolbar,
            text="Clear",
            command=self._clear_output
        )
        clear_btn.pack(side=tk.LEFT, padx=(10, 0))
        
        # Refresh button
        refresh_btn = ttk.Button(
            toolbar,
            text="Refresh",
            command=self._refresh_output
        )
        refresh_btn.pack(side=tk.LEFT, padx=(5, 0))
        
        # Save button
        save_btn = ttk.Button(
            toolbar,
            text="Save to File",
            command=self._save_output
        )
        save_btn.pack(side=tk.RIGHT)
        
        # Create text widget with scrollbar
        self.text_widget = scrolledtext.ScrolledText(
            main_frame,
            wrap=tk.WORD,
            font=("Consolas", 10),
            bg="black",
            fg="white",
            insertbackground="white"
        )
        self.text_widget.pack(fill=tk.BOTH, expand=True)
        
        # Configure text tags for different types of output
        self.text_widget.tag_configure("error", foreground="red")
        self.text_widget.tag_configure("warning", foreground="yellow")
        self.text_widget.tag_configure("info", foreground="cyan")
        
        # Load initial output
        self._refresh_output()
    
    def _toggle_auto_scroll(self) -> None:
        """Toggle auto-scroll functionality."""
        self.auto_scroll = self.auto_scroll_var.get()
    
    def _clear_output(self) -> None:
        """Clear the output display."""
        if self.text_widget:
            self.text_widget.delete(1.0, tk.END)
    
    def _refresh_output(self) -> None:
        """Refresh the output display with current data."""
        if not self.text_widget:
            return
        
        try:
            output_lines = self.get_output_callback()
            
            # Clear current content
            self.text_widget.delete(1.0, tk.END)
            
            # Add all lines
            for line in output_lines:
                self._add_line(line)
            
            # Scroll to bottom if auto-scroll is enabled
            if self.auto_scroll:
                self.text_widget.see(tk.END)
        
        except Exception as e:
            print(f"Error refreshing console output: {e}")
    
    def _add_line(self, line: str) -> None:
        """
        Add a line to the text widget with appropriate formatting.
        
        Args:
            line: Line to add
        """
        if not self.text_widget:
            return
        
        # Determine the tag based on content
        tag = None
        line_lower = line.lower()
        if "error" in line_lower or "exception" in line_lower or "traceback" in line_lower:
            tag = "error"
        elif "warning" in line_lower or "warn" in line_lower:
            tag = "warning"
        elif "info" in line_lower or "debug" in line_lower:
            tag = "info"
        
        # Insert the line
        if tag:
            self.text_widget.insert(tk.END, line + "\n", tag)
        else:
            self.text_widget.insert(tk.END, line + "\n")
    
    def _save_output(self) -> None:
        """Save the current output to a file."""
        if not self.text_widget:
            return
        
        from tkinter import filedialog, messagebox
        
        try:
            filename = filedialog.asksaveasfilename(
                title=f"Save Console Output - {self.app_name}",
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )
            
            if filename:
                content = self.text_widget.get(1.0, tk.END)
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(content)
                
                messagebox.showinfo("Success", f"Output saved to {filename}")
        
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save output: {e}")
    
    def _start_updating(self) -> None:
        """Start the background update thread."""
        if self._update_thread is None or not self._update_thread.is_alive():
            self._stop_updating = False
            self._update_thread = threading.Thread(target=self._update_loop, daemon=True)
            self._update_thread.start()
    
    def _update_loop(self) -> None:
        """Background loop to update the console output."""
        import time
        
        last_line_count = 0
        
        while not self._stop_updating and self.window:
            try:
                if self.text_widget and self.is_visible:
                    output_lines = self.get_output_callback()
                    current_line_count = len(output_lines)
                    
                    # Only update if there are new lines
                    if current_line_count > last_line_count:
                        # Add new lines
                        new_lines = output_lines[last_line_count:]
                        
                        # Schedule GUI update in main thread
                        if self.window:
                            self.window.after(0, self._add_new_lines, new_lines)
                        last_line_count = current_line_count
                    elif current_line_count < last_line_count:
                        # Output was cleared or reset, refresh everything
                        if self.window:
                            self.window.after(0, self._refresh_output)
                        last_line_count = current_line_count
                
                time.sleep(0.5)  # Update every 0.5 seconds for better responsiveness
            
            except Exception as e:
                print(f"Error in console update loop: {e}")
                time.sleep(1)  # Wait before retrying
    
    def _add_new_lines(self, new_lines: List[str]) -> None:
        """
        Add new lines to the text widget (called from main thread).
        
        Args:
            new_lines: List of new lines to add
        """
        if not self.text_widget:
            return
        
        for line in new_lines:
            self._add_line(line)
        
        # Auto-scroll if enabled
        if self.auto_scroll:
            self.text_widget.see(tk.END)
    
    def add_output_line(self, line: str, is_error: bool = False) -> None:
        """
        Add a single output line (can be called from any thread).
        
        Args:
            line: Output line to add
            is_error: Whether this is an error line
        """
        if self.window and self.text_widget:
            # Schedule GUI update in main thread
            self.window.after(0, self._add_line, line)
            
            if self.auto_scroll:
                self.window.after(0, lambda: self.text_widget.see(tk.END))
