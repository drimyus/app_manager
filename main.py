#!/usr/bin/env python3
"""
Python Application Manager - Main Entry Point

A GUI application for managing multiple Python applications with their virtual environments.
"""

import sys
import os
import tkinter as tk
from tkinter import messagebox

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

try:
    from src.gui.main_window import MainWindow
except ImportError as e:
    print(f"Error importing modules: {e}")
    print("Make sure all dependencies are installed: pip install -r requirements.txt")
    sys.exit(1)


def main():
    """Main entry point for the application."""
    try:
        # Create and run the main window
        app = MainWindow()
        app.run()
    
    except KeyboardInterrupt:
        print("\nApplication interrupted by user")
        sys.exit(0)
    
    except Exception as e:
        error_msg = f"An unexpected error occurred: {e}"
        print(error_msg)
        
        # Try to show error in GUI if possible
        try:
            root = tk.Tk()
            root.withdraw()  # Hide the root window
            messagebox.showerror("Error", error_msg)
        except:
            pass  # If GUI fails, error is already printed
        
        sys.exit(1)


if __name__ == "__main__":
    main()
