# Task Automation Script

A comprehensive Python-based command-line application that automates common repetitive digital tasks such as file organization, batch renaming, and content processing.

## ✅ Implementation Status: COMPLETE

All core functionality has been implemented and tested successfully:

- ✅ **File Organization**: Fully functional with category-based organization
- ✅ **Batch File Renaming**: Complete with pattern-based renaming and conflict resolution
- ✅ **Content Processing**: Implemented with summarization, analysis, and keyword extraction
- ✅ **Interactive Menu System**: Working user-friendly interface
- ✅ **Safety Features**: Backup system, preview mode, and error handling operational
- ✅ **Cross-Platform Support**: Windows path validation fixed, works across platforms
- ✅ **Command-Line Interface**: Full CLI with help system and argument parsing
- ✅ **Configuration Management**: JSON-based config with validation

## Features

- **File Organization**: Automatically categorize and organize files by type into folders (documents, images, videos, audio, archives, code, spreadsheets, presentations)
- **Batch File Renaming**: Rename multiple files using customizable patterns with conflict resolution and preview
- **Content Processing**: Analyze and summarize text files with statistics, word frequency analysis, and keyword extraction
- **Interactive Menu**: User-friendly menu system for task selection and execution
- **Safety Features**: Preview mode, automatic backups, comprehensive error handling, and file integrity verification
- **Cross-Platform**: Works on Windows, macOS, and Linux with proper path handling

## Installation

1. Clone or download this repository
2. Install required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### Interactive Mode

Run the script without arguments to enter interactive mode:

```bash
python -m task_automation
```

This will display a menu where you can select from available tasks.

### Command Line Mode

#### File Organization

Organize files in a directory:
```bash
python -m task_automation organize /path/to/directory
```

Preview changes without executing:
```bash
python -m task_automation organize /path/to/directory --preview
```

#### Batch File Renaming

Rename files using a pattern:
```bash
python -m task_automation rename /path/to/directory --pattern "IMG_{counter:03d}"
```

Available pattern variables:
- `{name}`: Original filename without extension
- `{ext}`: File extension (with dot)
- `{counter}`: Sequential number starting from 1
- `{counter:03d}`: Zero-padded counter (e.g., 001, 002)
- `{date}`: Current date (YYYY-MM-DD)
- `{time}`: Current time (HH-MM-SS)

#### Content Processing

Analyze and summarize text files:
```bash
# Note: Content processing is available through interactive mode
python -m task_automation
# Then select option 3 for Content Processing
```

Available operations:
- `summarize`: Create summaries of text files with statistics
- `analyze`: Perform detailed text analysis with word frequency
- `extract_keywords`: Extract and rank keywords from text content

## Testing

The implementation has been thoroughly tested with:

- ✅ **Unit Tests**: Core functionality validation
- ✅ **Integration Tests**: End-to-end workflow testing  
- ✅ **Cross-Platform Tests**: Windows path handling verification
- ✅ **Safety Tests**: Backup and error handling validation
- ✅ **Interactive Tests**: Menu system and user interface testing

Run the test suite:
```bash
python final_test.py
```

## Configuration

The application creates a configuration file at `~/.task_automation_config.json` with default settings. You can modify:

- Backup settings
- Preview mode
- Log levels
- File categories and extensions
- Maximum file sizes

## Safety Features

- **Preview Mode**: See what changes will be made before execution
- **Automatic Backups**: Create backups of files before modifications (when enabled)
- **Conflict Resolution**: Handle naming conflicts automatically
- **Error Handling**: Comprehensive error logging and recovery

## Project Structure

```
task_automation/
├── core/           # Core interfaces and configuration
├── modules/        # Task modules (file organizer, batch renamer, etc.)
├── utils/          # Utility functions (filesystem, safety, logging)
├── ui/             # User interface components
├── app.py          # Main application class
└── __main__.py     # Entry point
```

## Requirements

- Python 3.8+
- pathlib (built-in)
- argparse (built-in)
- logging (built-in)
- json (built-in)

## License

This project is open source and available under the MIT License.