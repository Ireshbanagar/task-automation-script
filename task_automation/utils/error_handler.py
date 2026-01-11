"""Error handling utilities for the task automation script."""

import logging
import traceback
from typing import Any, Callable, Optional, Dict
from functools import wraps
from pathlib import Path

from .exceptions import TaskAutomationError, FileSystemError, ValidationError


class ErrorHandler:
    """Centralized error handling and logging."""
    
    def __init__(self, logger_name: str = __name__):
        self.logger = logging.getLogger(logger_name)
        self.error_counts = {}
    
    def handle_file_system_error(self, operation: str, path: Path, error: Exception) -> str:
        """Handle file system related errors."""
        error_msg = f"File system error during {operation} on {path}: {str(error)}"
        self.logger.error(error_msg)
        self._increment_error_count("file_system")
        return error_msg
    
    def handle_validation_error(self, field: str, value: Any, error: Exception) -> str:
        """Handle validation errors."""
        error_msg = f"Validation error for {field} with value '{value}': {str(error)}"
        self.logger.error(error_msg)
        self._increment_error_count("validation")
        return error_msg
    
    def handle_processing_error(self, item: str, error: Exception) -> str:
        """Handle processing errors."""
        error_msg = f"Processing error for {item}: {str(error)}"
        self.logger.error(error_msg)
        self._increment_error_count("processing")
        return error_msg
    
    def handle_unexpected_error(self, context: str, error: Exception) -> str:
        """Handle unexpected errors with full traceback."""
        error_msg = f"Unexpected error in {context}: {str(error)}"
        self.logger.error(error_msg)
        self.logger.debug(traceback.format_exc())
        self._increment_error_count("unexpected")
        return error_msg
    
    def _increment_error_count(self, error_type: str) -> None:
        """Increment error count for a specific type."""
        self.error_counts[error_type] = self.error_counts.get(error_type, 0) + 1
    
    def get_error_summary(self) -> Dict[str, int]:
        """Get summary of error counts."""
        return self.error_counts.copy()
    
    def reset_error_counts(self) -> None:
        """Reset error counts."""
        self.error_counts.clear()


def safe_execute(error_handler: ErrorHandler, context: str = "operation"):
    """Decorator for safe execution with error handling."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except TaskAutomationError as e:
                error_msg = error_handler.handle_processing_error(context, e)
                return None, error_msg
            except Exception as e:
                error_msg = error_handler.handle_unexpected_error(context, e)
                return None, error_msg
        return wrapper
    return decorator


def validate_path(path: Path, must_exist: bool = True, must_be_dir: bool = False) -> None:
    """Validate a file path with comprehensive error handling."""
    if must_exist and not path.exists():
        raise FileSystemError(f"Path does not exist: {path}")
    
    if must_be_dir and path.exists() and not path.is_dir():
        raise FileSystemError(f"Path is not a directory: {path}")
    
    if not must_be_dir and path.exists() and not path.is_file():
        raise FileSystemError(f"Path is not a file: {path}")


def validate_required_field(field_name: str, value: Any) -> None:
    """Validate that a required field has a value."""
    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValidationError(f"Required field '{field_name}' is missing or empty")


def safe_file_operation(operation: str, path: Path, error_handler: ErrorHandler):
    """Context manager for safe file operations."""
    class SafeFileOperation:
        def __enter__(self):
            return self
        
        def __exit__(self, exc_type, exc_val, exc_tb):
            if exc_type is not None:
                error_handler.handle_file_system_error(operation, path, exc_val)
                return False  # Re-raise the exception
            return True
    
    return SafeFileOperation()


def create_user_friendly_error_message(error: Exception) -> str:
    """Create user-friendly error messages from exceptions."""
    if isinstance(error, FileSystemError):
        return f"File operation failed: {str(error)}"
    elif isinstance(error, ValidationError):
        return f"Invalid input: {str(error)}"
    elif isinstance(error, PermissionError):
        return f"Permission denied: {str(error)}"
    elif isinstance(error, FileNotFoundError):
        return f"File not found: {str(error)}"
    elif isinstance(error, OSError):
        return f"System error: {str(error)}"
    else:
        return f"An error occurred: {str(error)}"


def log_operation_start(logger: logging.Logger, operation: str, details: Dict[str, Any]) -> None:
    """Log the start of an operation."""
    logger.info(f"Starting {operation}")
    for key, value in details.items():
        logger.debug(f"  {key}: {value}")


def log_operation_end(logger: logging.Logger, operation: str, success: bool, 
                     duration: float, details: Optional[Dict[str, Any]] = None) -> None:
    """Log the end of an operation."""
    status = "completed successfully" if success else "failed"
    logger.info(f"{operation} {status} in {duration:.2f} seconds")
    
    if details:
        for key, value in details.items():
            logger.debug(f"  {key}: {value}")


class ProgressTracker:
    """Track progress of long-running operations."""
    
    def __init__(self, total_items: int, logger: logging.Logger):
        self.total_items = total_items
        self.processed_items = 0
        self.failed_items = 0
        self.logger = logger
    
    def update(self, success: bool = True) -> None:
        """Update progress counters."""
        self.processed_items += 1
        if not success:
            self.failed_items += 1
        
        # Log progress every 10% or every 100 items
        if (self.processed_items % max(1, self.total_items // 10) == 0 or 
            self.processed_items % 100 == 0):
            self._log_progress()
    
    def _log_progress(self) -> None:
        """Log current progress."""
        percentage = (self.processed_items / self.total_items) * 100
        self.logger.info(f"Progress: {self.processed_items}/{self.total_items} "
                        f"({percentage:.1f}%) - {self.failed_items} failed")
    
    def get_summary(self) -> Dict[str, int]:
        """Get progress summary."""
        return {
            "total": self.total_items,
            "processed": self.processed_items,
            "successful": self.processed_items - self.failed_items,
            "failed": self.failed_items
        }