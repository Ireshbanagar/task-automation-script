"""Custom exceptions for the task automation script."""


class TaskAutomationError(Exception):
    """Base exception for task automation errors."""
    pass


class FileSystemError(TaskAutomationError):
    """Raised when file system operations fail."""
    pass


class ValidationError(TaskAutomationError):
    """Raised when input validation fails."""
    pass


class ConfigurationError(TaskAutomationError):
    """Raised when configuration is invalid."""
    pass


class PatternError(TaskAutomationError):
    """Raised when naming patterns are invalid."""
    pass


class ProcessingError(TaskAutomationError):
    """Raised when file processing fails."""
    pass


class SafetyError(TaskAutomationError):
    """Raised when safety checks fail."""
    pass