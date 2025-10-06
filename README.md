# Python Application Manager

A modern GUI application for managing multiple Python applications with their virtual environments. Built with Tkinter, this tool provides an intuitive interface to start, stop, monitor, and configure Python applications running in different virtual environments.

## Features

### 🚀 **Application Management**
- **Start/Stop/Restart** Python applications with a single click
- **Real-time status monitoring** with PID and uptime tracking
- **Auto-restart functionality** for critical applications
- **Process isolation** using virtual environments

### 🖥️ **Modern GUI Interface**
- **Clean, intuitive Tkinter interface** optimized for Ubuntu
- **Application list view** with sortable columns
- **Real-time console output viewer** with syntax highlighting
- **Configuration dialogs** with path validation

### ⚙️ **Configuration Management**
- **Persistent configuration** stored in JSON format
- **Virtual environment support** with automatic Python executable detection
- **Environment variables** management per application
- **Working directory** and command-line arguments support
- **Path browsing** with file/directory dialogs

### 📊 **Monitoring & Debugging**
- **Live console output** with error highlighting
- **Output history** with configurable buffer size
- **Save console output** to files
- **Process status tracking** (running, stopped, crashed)

## Installation

### Prerequisites
- Python 3.7 or higher
- Ubuntu/Linux operating system
- Tkinter (usually included with Python)

### Setup
1. **Clone or download** the project to your desired location
2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Make the main script executable** (optional):
   ```bash
   chmod +x main.py
   ```

## Usage

### Starting the Application Manager
```bash
python3 main.py
```

### Adding a New Application
1. Click **"Add Application"** in the toolbar
2. Fill in the required information:
   - **Application Name**: Unique identifier for your app
   - **Script Path**: Path to your Python script (e.g., `/path/to/your/app.py`)
   - **Virtual Environment Path**: Path to your venv directory (e.g., `/path/to/venv`)
   - **Working Directory**: Optional working directory for your script
   - **Command Line Arguments**: Optional arguments to pass to your script

3. Configure advanced options:
   - **Auto-restart**: Automatically restart if the application crashes
   - **Environment Variables**: Set custom environment variables

4. Click **"Validate Paths"** to ensure all paths are correct
5. Click **"OK"** to save the configuration

### Managing Applications
- **Start**: Click the "Start" button or double-click an application
- **Stop**: Click the "Stop" button to gracefully terminate
- **Restart**: Click "Restart" to stop and start the application
- **View Console**: Click "View Console" to see real-time output
- **Edit**: Select an application and click "Edit Application"
- **Remove**: Select an application and click "Remove Application"

### Console Viewer Features
- **Real-time output**: See stdout and stderr in real-time
- **Syntax highlighting**: Errors in red, warnings in yellow, info in cyan
- **Auto-scroll**: Automatically scroll to new output (toggleable)
- **Save output**: Export console output to text files
- **Clear output**: Clear the current display
- **Manual refresh**: Force refresh the output display

## Project Structure

```
app_manager/
├── main.py                     # Main entry point
├── requirements.txt            # Python dependencies
├── README.md                   # This file
├── config/
│   └── apps.json              # Application configurations
└── src/
    ├── __init__.py
    ├── core/                  # Core functionality
    │   ├── __init__.py
    │   ├── app_manager.py     # Main application manager
    │   └── process_manager.py # Process management
    ├── gui/                   # GUI components
    │   ├── __init__.py
    │   ├── main_window.py     # Main window
    │   ├── app_config_dialog.py # Configuration dialog
    │   └── console_viewer.py  # Console output viewer
    ├── models/                # Data models
    │   ├── __init__.py
    │   └── app_config.py      # Application configuration model
    └── utils/                 # Utilities
        ├── __init__.py
        └── config_manager.py  # Configuration file management
```

## Configuration File Format

Applications are stored in `config/apps.json`:

```json
{
  "version": "1.0",
  "applications": [
    {
      "name": "My Web App",
      "script_path": "/path/to/app.py",
      "venv_path": "/path/to/venv",
      "working_dir": "/path/to/working/dir",
      "args": "--port 8080 --debug",
      "env_vars": {
        "DATABASE_URL": "sqlite:///app.db",
        "DEBUG": "true"
      },
      "auto_restart": true
    }
  ]
}
```

## Virtual Environment Setup

For each Python application you want to manage:

1. **Create a virtual environment**:
   ```bash
   python3 -m venv /path/to/your/venv
   ```

2. **Activate and install dependencies**:
   ```bash
   source /path/to/your/venv/bin/activate
   pip install your-app-dependencies
   ```

3. **Add the application** using the GUI with the venv path

## Advanced Features

### Environment Variables
- Set custom environment variables per application
- Useful for configuration, API keys, database URLs
- Variables are inherited by the child process

### Auto-restart
- Applications can be configured to automatically restart on crash
- 2-second delay prevents rapid restart loops
- Only restarts on non-zero exit codes

### Process Management
- Each application runs in its own process
- Process isolation using virtual environments
- Graceful shutdown with fallback to force kill
- Real-time process monitoring

### Console Output
- Captures both stdout and stderr
- Configurable output buffer (default: 1000 lines)
- Thread-safe output handling
- Real-time updates with minimal performance impact

## Troubleshooting

### Common Issues

**Application won't start:**
- Verify the script path exists and is executable
- Check that the virtual environment path is correct
- Ensure the Python executable exists in the venv (`venv/bin/python`)
- Validate working directory permissions

**Console output not showing:**
- Check if the application is actually producing output
- Some applications buffer output - try flushing stdout in your script
- Verify the application is running (check status column)

**Path validation fails:**
- Ensure all paths use absolute paths, not relative
- Check file and directory permissions
- Verify virtual environment is properly created

**GUI not responding:**
- Close and restart the application manager
- Check system resources (memory, CPU)
- Verify Tkinter is properly installed

### Performance Tips
- Limit the number of simultaneously running applications
- Use the console viewer sparingly for high-output applications
- Clear console output regularly for long-running applications
- Monitor system resources when running multiple applications

## Development

### Code Structure
- **Clean architecture** with separation of concerns
- **Comprehensive docstrings** for all classes and methods
- **Type hints** throughout the codebase
- **Error handling** with user-friendly messages

### Extending the Application
- Add new GUI components in `src/gui/`
- Extend core functionality in `src/core/`
- Add new configuration options in `src/models/app_config.py`
- Implement new utilities in `src/utils/`

## License

This project is open source and available under the MIT License.

## Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues for bugs and feature requests.

---

**Built with ❤️ for Python developers who need to manage multiple applications efficiently.**
