"""Core interfaces and data models for the task automation system."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime


@dataclass
class TaskResult:
    """Result of a task execution."""
    success: bool
    message: str
    files_processed: int
    errors: List[str] = field(default_factory=list)
    execution_time: float = 0.0
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PreviewResult:
    """Result of a task preview operation."""
    operations: List[str]
    estimated_changes: int
    potential_conflicts: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


@dataclass
class FileAnalysis:
    """Analysis results for a text file."""
    file_path: Path
    word_count: int
    character_count: int
    line_count: int
    summary: str
    top_words: Dict[str, int]
    file_size: int
    analysis_time: datetime = field(default_factory=datetime.now)


@dataclass
class TextStatistics:
    """Statistical information about text content."""
    word_count: int
    character_count: int
    line_count: int
    sentence_count: int
    paragraph_count: int
    average_words_per_sentence: float
    reading_time_minutes: float


class TaskModule(ABC):
    """Abstract base class for all task modules."""
    
    @abstractmethod
    def execute(self, options: Dict[str, Any]) -> TaskResult:
        """Execute the task with given options."""
        pass
    
    @abstractmethod
    def preview(self, options: Dict[str, Any]) -> PreviewResult:
        """Preview what the task would do without executing it."""
        pass
    
    @abstractmethod
    def get_configuration_schema(self) -> Dict[str, Any]:
        """Get the configuration schema for this task."""
        pass
    
    @abstractmethod
    def validate_options(self, options: Dict[str, Any]) -> List[str]:
        """Validate task options and return list of errors."""
        pass