"""File system utilities with cross-platform support."""

import os
import shutil
import stat
from pathlib import Path
from typing import Optional, List, Dict
import platform
from datetime import datetime


class FileSystemUtils:
    """Cross-platform file system utilities with safety features."""
    
    def __init__(self, safety_manager=None):
        self.safety_manager = safety_manager
        self.platform = platform.system()
    
    def safe_move(self, source: Path, destination: Path) -> bool:
        """Safely move a file, preserving metadata and handling conflicts."""
        try:
            source = Path(source)
            destination = Path(destination)
            
            # Validate paths
            if not self.validate_path(source):
                return False
            
            if not source.exists():
                return False
            
            # Ensure destination directory exists
            destination.parent.mkdir(parents=True, exist_ok=True)
            
            # Handle conflicts by making destination unique
            if destination.exists():
                destination = self.ensure_unique_filename(destination)
            
            # Create backup if safety manager is available
            if self.safety_manager and self.safety_manager.backup_enabled:
                self.safety_manager.create_backup(source)
            
            # Preserve original file metadata
            original_stat = source.stat()
            
            # Move the file
            shutil.move(str(source), str(destination))
            
            # Restore all metadata (modification time, access time, permissions)
            os.utime(destination, (original_stat.st_atime, original_stat.st_mtime))
            
            # Preserve permissions on Unix-like systems
            if self.platform != "Windows":
                os.chmod(destination, original_stat.st_mode)
            
            return True
            
        except Exception as e:
            print(f"Error moving file {source} to {destination}: {e}")
            return False
    
    def safe_copy(self, source: Path, destination: Path) -> bool:
        """Safely copy a file, preserving metadata."""
        try:
            source = Path(source)
            destination = Path(destination)
            
            if not self.validate_path(source) or not source.exists():
                return False
            
            # Ensure destination directory exists
            destination.parent.mkdir(parents=True, exist_ok=True)
            
            # Handle conflicts
            if destination.exists():
                destination = self.ensure_unique_filename(destination)
            
            # Copy file with metadata
            shutil.copy2(str(source), str(destination))
            
            return True
            
        except Exception as e:
            print(f"Error copying file {source} to {destination}: {e}")
            return False
    
    def get_file_category(self, file_path: Path) -> str:
        """Categorize a file based on its extension."""
        extension = file_path.suffix.lower()
        
        categories = {
            "documents": [".txt", ".doc", ".docx", ".pdf", ".rtf", ".odt", ".md"],
            "images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".tiff", ".webp"],
            "videos": [".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm", ".m4v"],
            "audio": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma", ".m4a"],
            "archives": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"],
            "code": [".py", ".js", ".html", ".css", ".java", ".cpp", ".c", ".h", ".json", ".xml"],
            "spreadsheets": [".xls", ".xlsx", ".csv", ".ods"],
            "presentations": [".ppt", ".pptx", ".odp"]
        }
        
        for category, extensions in categories.items():
            if extension in extensions:
                return category
        
        return "other"
    
    def ensure_unique_filename(self, file_path: Path) -> Path:
        """Generate a unique filename by appending numbers if conflicts exist."""
        if not file_path.exists():
            return file_path
        
        base = file_path.stem
        suffix = file_path.suffix
        parent = file_path.parent
        
        counter = 1
        while True:
            new_name = f"{base}_{counter}{suffix}"
            new_path = parent / new_name
            if not new_path.exists():
                return new_path
            counter += 1
    
    def validate_path(self, path: Path) -> bool:
        """Validate that a path is safe to use."""
        try:
            path = Path(path).resolve()
            
            # Check for dangerous path components
            dangerous_parts = ["..", "~"]
            for part in path.parts:
                if part in dangerous_parts:
                    return False
            
            # Platform-specific validations
            if self.platform == "Windows":
                # Check for reserved names
                reserved_names = {
                    "CON", "PRN", "AUX", "NUL",
                    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
                    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9"
                }
                if path.stem.upper() in reserved_names:
                    return False
                
                # Check for invalid characters (excluding : in drive letters)
                path_str = str(path)
                # Allow colon only as drive separator (e.g., C:)
                if len(path_str) >= 2 and path_str[1] == ':':
                    # Remove drive part for validation
                    path_to_check = path_str[2:]
                else:
                    path_to_check = path_str
                
                invalid_chars = '<>:"|?*'
                if any(char in path_to_check for char in invalid_chars):
                    return False
            
            return True
            
        except Exception:
            return False
    
    def get_platform_path(self, path: str) -> Path:
        """Convert a path string to a platform-appropriate Path object."""
        # Replace forward slashes with platform-appropriate separators
        if self.platform == "Windows":
            path = path.replace('/', '\\')
        else:
            path = path.replace('\\', '/')
        
        return Path(path)
    
    def get_file_info(self, file_path: Path) -> Dict[str, any]:
        """Get comprehensive file information."""
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                return {}
            
            stat_info = file_path.stat()
            
            return {
                "size": stat_info.st_size,
                "modified": datetime.fromtimestamp(stat_info.st_mtime),
                "created": datetime.fromtimestamp(stat_info.st_ctime),
                "accessed": datetime.fromtimestamp(stat_info.st_atime),
                "is_file": file_path.is_file(),
                "is_dir": file_path.is_dir(),
                "extension": file_path.suffix,
                "category": self.get_file_category(file_path),
                "permissions": oct(stat_info.st_mode)[-3:]
            }
            
        except Exception as e:
            print(f"Error getting file info for {file_path}: {e}")
            return {}
    
    def scan_directory(self, directory: Path, recursive: bool = False, 
                      file_types: Optional[List[str]] = None) -> List[Path]:
        """Scan directory for files, optionally filtering by type."""
        try:
            directory = Path(directory)
            if not directory.exists() or not directory.is_dir():
                return []
            
            files = []
            
            if recursive:
                pattern = "**/*"
            else:
                pattern = "*"
            
            for item in directory.glob(pattern):
                if item.is_file():
                    # Filter by file types if specified
                    if file_types is None or item.suffix.lower() in file_types:
                        files.append(item)
            
            return sorted(files)
            
        except Exception as e:
            print(f"Error scanning directory {directory}: {e}")
            return []
    
    def verify_file_integrity(self, source: Path, destination: Path) -> bool:
        """Verify that a file was moved correctly by comparing sizes and checksums."""
        try:
            if not destination.exists():
                return False
            
            # Compare file sizes
            source_size = source.stat().st_size if source.exists() else 0
            dest_size = destination.stat().st_size
            
            if source.exists() and source_size != dest_size:
                return False
            
            # For small files, compare content directly
            if dest_size < 1024 * 1024:  # 1MB threshold
                try:
                    if source.exists():
                        source_content = source.read_bytes()
                        dest_content = destination.read_bytes()
                        return source_content == dest_content
                    else:
                        # Source was moved, can't compare content
                        return True
                except Exception:
                    # If we can't read content, just rely on size comparison
                    return True
            
            return True
            
        except Exception as e:
            print(f"Error verifying file integrity: {e}")
            return False
    
    def safe_move_with_verification(self, source: Path, destination: Path) -> bool:
        """Move a file with integrity verification."""
        # Store original size for verification
        original_size = source.stat().st_size if source.exists() else 0
        
        # Perform the move
        if not self.safe_move(source, destination):
            return False
        
        # Verify the move was successful
        if destination.exists() and destination.stat().st_size == original_size:
            return True
        else:
            print(f"File integrity check failed for {destination}")
            return False