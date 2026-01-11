"""Configuration management for the task automation system."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Any, Optional
import json
import os


@dataclass
class AppConfig:
    """Main application configuration."""
    backup_enabled: bool = True
    preview_mode: bool = True
    log_level: str = "INFO"
    default_categories: Dict[str, List[str]] = field(default_factory=lambda: {
        "documents": [".txt", ".doc", ".docx", ".pdf", ".rtf", ".odt"],
        "images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".tiff"],
        "videos": [".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm"],
        "audio": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma"],
        "archives": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2"],
        "code": [".py", ".js", ".html", ".css", ".java", ".cpp", ".c", ".h"]
    })
    max_file_size_mb: int = 100
    backup_directory: str = "backups"
    

@dataclass
class TaskOptions:
    """Options for task execution."""
    source_directory: Path
    preview_only: bool = False
    backup_files: bool = True
    custom_settings: Dict[str, Any] = field(default_factory=dict)
    target_directory: Optional[Path] = None
    pattern: Optional[str] = None
    recursive: bool = False


class ConfigurationManager:
    """Manages application configuration loading and saving."""
    
    def __init__(self, config_file: Optional[Path] = None):
        self.config_file = config_file or Path.home() / ".task_automation_config.json"
        self._config: Optional[AppConfig] = None
    
    def load_config(self) -> AppConfig:
        """Load configuration from file or create default."""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    data = json.load(f)
                self._config = AppConfig(**data)
            except (json.JSONDecodeError, TypeError) as e:
                print(f"Warning: Could not load config file: {e}")
                self._config = AppConfig()
        else:
            self._config = AppConfig()
        
        return self._config
    
    def save_config(self, config: AppConfig) -> bool:
        """Save configuration to file."""
        try:
            # Ensure directory exists
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Convert dataclass to dict for JSON serialization
            config_dict = {
                "backup_enabled": config.backup_enabled,
                "preview_mode": config.preview_mode,
                "log_level": config.log_level,
                "default_categories": config.default_categories,
                "max_file_size_mb": config.max_file_size_mb,
                "backup_directory": config.backup_directory
            }
            
            with open(self.config_file, 'w') as f:
                json.dump(config_dict, f, indent=2)
            
            self._config = config
            return True
        except Exception as e:
            print(f"Error saving config: {e}")
            return False
    
    def get_config(self) -> AppConfig:
        """Get current configuration, loading if necessary."""
        if self._config is None:
            return self.load_config()
        return self._config
    
    def get_setting(self, key: str, default: Any = None) -> Any:
        """Get a specific setting value."""
        config = self.get_config()
        return getattr(config, key, default)
    
    def set_setting(self, key: str, value: Any) -> bool:
        """Set a specific setting value."""
        return self.update_setting(key, value)
    
    def update_setting(self, key: str, value: Any) -> bool:
        """Update a single configuration setting."""
        config = self.get_config()
        if hasattr(config, key):
            setattr(config, key, value)
            return self.save_config(config)
        return False
    
    def reset_to_defaults(self) -> bool:
        """Reset configuration to default values."""
        default_config = AppConfig()
        return self.save_config(default_config)
    
    def validate_config(self, config: AppConfig) -> List[str]:
        """Validate configuration and return list of errors."""
        errors = []
        
        # Validate log level
        valid_log_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if config.log_level not in valid_log_levels:
            errors.append(f"Invalid log level: {config.log_level}")
        
        # Validate max file size
        if config.max_file_size_mb <= 0:
            errors.append("Max file size must be positive")
        
        # Validate backup directory
        if not config.backup_directory or not config.backup_directory.strip():
            errors.append("Backup directory cannot be empty")
        
        # Validate categories
        if not config.default_categories:
            errors.append("Default categories cannot be empty")
        
        for category, extensions in config.default_categories.items():
            if not category or not category.strip():
                errors.append("Category name cannot be empty")
            if not extensions:
                errors.append(f"Category '{category}' must have at least one extension")
            for ext in extensions:
                if not ext.startswith('.'):
                    errors.append(f"Extension '{ext}' in category '{category}' must start with '.'")
        
        return errors
    
    def get_category_for_extension(self, extension: str) -> str:
        """Get the category for a given file extension."""
        config = self.get_config()
        extension = extension.lower()
        
        for category, extensions in config.default_categories.items():
            if extension in extensions:
                return category
        
        return "other"
    
    def add_extension_to_category(self, category: str, extension: str) -> bool:
        """Add a file extension to a category."""
        config = self.get_config()
        
        if not extension.startswith('.'):
            extension = '.' + extension
        
        extension = extension.lower()
        
        if category not in config.default_categories:
            config.default_categories[category] = []
        
        if extension not in config.default_categories[category]:
            config.default_categories[category].append(extension)
            return self.save_config(config)
        
        return True  # Already exists
    
    def remove_extension_from_category(self, category: str, extension: str) -> bool:
        """Remove a file extension from a category."""
        config = self.get_config()
        
        if not extension.startswith('.'):
            extension = '.' + extension
        
        extension = extension.lower()
        
        if category in config.default_categories:
            if extension in config.default_categories[category]:
                config.default_categories[category].remove(extension)
                return self.save_config(config)
        
        return False
    
    def export_config(self, export_path: Path) -> bool:
        """Export configuration to a specified file."""
        try:
            config = self.get_config()
            config_dict = {
                "backup_enabled": config.backup_enabled,
                "preview_mode": config.preview_mode,
                "log_level": config.log_level,
                "default_categories": config.default_categories,
                "max_file_size_mb": config.max_file_size_mb,
                "backup_directory": config.backup_directory
            }
            
            with open(export_path, 'w') as f:
                json.dump(config_dict, f, indent=2)
            
            return True
        except Exception as e:
            print(f"Error exporting config: {e}")
            return False
    
    def import_config(self, import_path: Path) -> bool:
        """Import configuration from a specified file."""
        try:
            with open(import_path, 'r') as f:
                data = json.load(f)
            
            config = AppConfig(**data)
            
            # Validate imported config
            errors = self.validate_config(config)
            if errors:
                print(f"Invalid configuration: {', '.join(errors)}")
                return False
            
            return self.save_config(config)
        except Exception as e:
            print(f"Error importing config: {e}")
            return False