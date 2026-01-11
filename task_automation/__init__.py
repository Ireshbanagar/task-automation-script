"""
Task Automation Script - A Python utility for automating repetitive digital tasks.

This package provides modules for:
- File organization and categorization
- Batch file renaming with patterns
- Content processing and text analysis
- Interactive menu-driven task selection
"""

__version__ = "1.0.0"
__author__ = "Task Automation Team"

from .core.interfaces import TaskModule, TaskResult, PreviewResult
from .core.config import AppConfig, TaskOptions

__all__ = [
    "TaskModule",
    "TaskResult", 
    "PreviewResult",
    "AppConfig",
    "TaskOptions"
]