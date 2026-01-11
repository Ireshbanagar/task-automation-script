"""Safety management for backup and preview operations."""

import shutil
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
from dataclasses import dataclass, asdict

from ..core.interfaces import PreviewResult


@dataclass
class BackupInfo:
    """Information about a backup operation."""
    original_path: str
    backup_path: str
    timestamp: str
    operation: str
    file_size: int


class SafetyManager:
    """Manages backup operations and preview mode functionality."""
    
    def __init__(self, config_manager):
        self.config_manager = config_manager
        config = config_manager.get_config()
        self.backup_directory = Path(config.backup_directory)
        self.backup_enabled = config.backup_enabled
        self.backup_log: List[BackupInfo] = []
        self._ensure_backup_directory()
    
    def _ensure_backup_directory(self):
        """Ensure backup directory exists."""
        if self.backup_enabled:
            self.backup_directory.mkdir(parents=True, exist_ok=True)
            
            # Create backup log file if it doesn't exist
            log_file = self.backup_directory / "backup_log.json"
            if not log_file.exists():
                log_file.write_text("[]")
    
    def create_backup(self, file_path: Path) -> Optional[Path]:
        """Create a backup of the specified file."""
        if not self.backup_enabled:
            return None
        
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                return None
            
            # Generate backup filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"{file_path.stem}_{timestamp}{file_path.suffix}"
            backup_path = self.backup_directory / backup_name
            
            # Ensure unique backup filename
            counter = 1
            while backup_path.exists():
                backup_name = f"{file_path.stem}_{timestamp}_{counter}{file_path.suffix}"
                backup_path = self.backup_directory / backup_name
                counter += 1
            
            # Copy file to backup location
            shutil.copy2(str(file_path), str(backup_path))
            
            # Log the backup
            backup_info = BackupInfo(
                original_path=str(file_path),
                backup_path=str(backup_path),
                timestamp=datetime.now().isoformat(),
                operation="backup",
                file_size=file_path.stat().st_size
            )
            
            self._log_backup(backup_info)
            
            return backup_path
            
        except Exception as e:
            print(f"Error creating backup for {file_path}: {e}")
            return None
    
    def _log_backup(self, backup_info: BackupInfo):
        """Log backup information to the backup log."""
        try:
            log_file = self.backup_directory / "backup_log.json"
            
            # Load existing log
            if log_file.exists():
                with open(log_file, 'r') as f:
                    log_data = json.load(f)
            else:
                log_data = []
            
            # Add new backup info
            log_data.append(asdict(backup_info))
            
            # Save updated log
            with open(log_file, 'w') as f:
                json.dump(log_data, f, indent=2)
            
            self.backup_log.append(backup_info)
            
        except Exception as e:
            print(f"Error logging backup: {e}")
    
    def restore_backup(self, backup_path: Path, original_path: Optional[Path] = None) -> bool:
        """Restore a file from backup."""
        try:
            backup_path = Path(backup_path)
            if not backup_path.exists():
                return False
            
            # Find original path from backup log if not provided
            if original_path is None:
                original_path = self._find_original_path(backup_path)
                if original_path is None:
                    return False
            
            original_path = Path(original_path)
            
            # Ensure destination directory exists
            original_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Restore the file
            shutil.copy2(str(backup_path), str(original_path))
            
            return True
            
        except Exception as e:
            print(f"Error restoring backup {backup_path}: {e}")
            return False
    
    def _find_original_path(self, backup_path: Path) -> Optional[Path]:
        """Find the original path for a backup file."""
        try:
            log_file = self.backup_directory / "backup_log.json"
            if not log_file.exists():
                return None
            
            with open(log_file, 'r') as f:
                log_data = json.load(f)
            
            for entry in log_data:
                if entry["backup_path"] == str(backup_path):
                    return Path(entry["original_path"])
            
            return None
            
        except Exception:
            return None
    
    def list_backups(self) -> List[BackupInfo]:
        """List all available backups."""
        try:
            log_file = self.backup_directory / "backup_log.json"
            if not log_file.exists():
                return []
            
            with open(log_file, 'r') as f:
                log_data = json.load(f)
            
            backups = []
            for entry in log_data:
                backup_info = BackupInfo(**entry)
                # Only include backups where the backup file still exists
                if Path(backup_info.backup_path).exists():
                    backups.append(backup_info)
            
            return sorted(backups, key=lambda x: x.timestamp, reverse=True)
            
        except Exception as e:
            print(f"Error listing backups: {e}")
            return []
    
    def cleanup_old_backups(self, days_to_keep: int = 30) -> int:
        """Clean up backups older than specified days."""
        if not self.backup_enabled:
            return 0
        
        try:
            cutoff_date = datetime.now().timestamp() - (days_to_keep * 24 * 60 * 60)
            removed_count = 0
            
            backups = self.list_backups()
            for backup in backups:
                backup_path = Path(backup.backup_path)
                if backup_path.exists():
                    backup_time = datetime.fromisoformat(backup.timestamp).timestamp()
                    if backup_time < cutoff_date:
                        backup_path.unlink()
                        removed_count += 1
            
            return removed_count
            
        except Exception as e:
            print(f"Error cleaning up backups: {e}")
            return 0
    
    def preview_operation(self, operation_name: str, files: List[Path], 
                         target_directory: Optional[Path] = None) -> PreviewResult:
        """Generate a preview of what an operation would do."""
        operations = []
        potential_conflicts = []
        warnings = []
        
        try:
            for file_path in files:
                file_path = Path(file_path)
                
                if not file_path.exists():
                    warnings.append(f"File does not exist: {file_path}")
                    continue
                
                if operation_name == "organize":
                    # Preview file organization
                    from .filesystem import FileSystemUtils
                    fs_utils = FileSystemUtils()
                    category = fs_utils.get_file_category(file_path)
                    
                    if target_directory:
                        target_path = target_directory / category / file_path.name
                    else:
                        target_path = file_path.parent / category / file_path.name
                    
                    operations.append(f"Move {file_path} → {target_path}")
                    
                    if target_path.exists():
                        potential_conflicts.append(f"Target exists: {target_path}")
                
                elif operation_name == "rename":
                    # Preview renaming (placeholder - actual pattern would be applied)
                    new_name = f"renamed_{file_path.name}"
                    new_path = file_path.parent / new_name
                    operations.append(f"Rename {file_path.name} → {new_name}")
                    
                    if new_path.exists():
                        potential_conflicts.append(f"Target exists: {new_path}")
                
                elif operation_name == "process":
                    # Preview content processing
                    operations.append(f"Analyze and summarize: {file_path}")
                    summary_path = file_path.parent / f"{file_path.stem}_summary.txt"
                    if summary_path.exists():
                        potential_conflicts.append(f"Summary file exists: {summary_path}")
            
            return PreviewResult(
                operations=operations,
                estimated_changes=len(operations),
                potential_conflicts=potential_conflicts,
                warnings=warnings
            )
            
        except Exception as e:
            return PreviewResult(
                operations=[],
                estimated_changes=0,
                potential_conflicts=[],
                warnings=[f"Error generating preview: {e}"]
            )
    
    def get_backup_statistics(self) -> Dict[str, Any]:
        """Get statistics about backup operations."""
        backups = self.list_backups()
        
        if not backups:
            return {
                "total_backups": 0,
                "total_size_mb": 0,
                "oldest_backup": None,
                "newest_backup": None
            }
        
        total_size = sum(backup.file_size for backup in backups)
        
        return {
            "total_backups": len(backups),
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "oldest_backup": min(backups, key=lambda x: x.timestamp).timestamp,
            "newest_backup": max(backups, key=lambda x: x.timestamp).timestamp,
            "backup_directory": str(self.backup_directory)
        }