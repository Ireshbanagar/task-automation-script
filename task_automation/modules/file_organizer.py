"""File organization module for categorizing and organizing files."""

import time
from pathlib import Path
from typing import Dict, List, Any, Set
from collections import defaultdict

from ..core.interfaces import TaskModule, TaskResult, PreviewResult
from ..utils.filesystem import FileSystemUtils
from ..utils.safety import SafetyManager


class FileOrganizer(TaskModule):
    """Module for organizing files by category based on file extensions."""
    
    def __init__(self, fs_utils: FileSystemUtils, safety_manager: SafetyManager):
        self.fs_utils = fs_utils
        self.safety_manager = safety_manager
    
    def execute(self, options: Dict[str, Any]) -> TaskResult:
        """Execute file organization task."""
        start_time = time.time()
        
        try:
            # Validate options
            validation_errors = self.validate_options(options)
            if validation_errors:
                return TaskResult(
                    success=False,
                    message=f"Invalid options: {', '.join(validation_errors)}",
                    files_processed=0,
                    errors=validation_errors
                )
            
            source_directory = Path(options["source_directory"])
            target_directory = Path(options.get("target_directory", source_directory))
            recursive = options.get("recursive", False)
            
            # Discover files
            files = self.fs_utils.scan_directory(source_directory, recursive=recursive)
            if not files:
                return TaskResult(
                    success=True,
                    message="No files found to organize",
                    files_processed=0,
                    execution_time=time.time() - start_time
                )
            
            # Categorize files
            file_categories = self.categorize_files(source_directory)
            
            # Create category directories
            categories_created = self.create_category_directories(target_directory, 
                                                                set(file_categories.keys()))
            
            # Move files to categories
            files_moved, errors = self.move_files_to_categories(file_categories, target_directory)
            
            execution_time = time.time() - start_time
            
            return TaskResult(
                success=len(errors) == 0,
                message=f"Organized {files_moved} files into {len(categories_created)} categories",
                files_processed=files_moved,
                errors=errors,
                execution_time=execution_time,
                details={
                    "categories_created": list(categories_created),
                    "files_by_category": {cat: len(files) for cat, files in file_categories.items()},
                    "total_files": len(files)
                }
            )
            
        except Exception as e:
            return TaskResult(
                success=False,
                message=f"Error during file organization: {str(e)}",
                files_processed=0,
                errors=[str(e)],
                execution_time=time.time() - start_time
            )
    
    def preview(self, options: Dict[str, Any]) -> PreviewResult:
        """Preview what the file organization would do."""
        try:
            # Validate options
            validation_errors = self.validate_options(options)
            if validation_errors:
                return PreviewResult(
                    operations=[],
                    estimated_changes=0,
                    warnings=validation_errors
                )
            
            source_directory = Path(options["source_directory"])
            target_directory = Path(options.get("target_directory", source_directory))
            recursive = options.get("recursive", False)
            
            # Discover files
            files = self.fs_utils.scan_directory(source_directory, recursive=recursive)
            
            if not files:
                return PreviewResult(
                    operations=["No files found to organize"],
                    estimated_changes=0
                )
            
            # Categorize files
            file_categories = self.categorize_files(source_directory)
            
            # Generate preview operations
            operations = []
            potential_conflicts = []
            
            # Show category creation operations
            for category in file_categories.keys():
                category_dir = target_directory / category
                if not category_dir.exists():
                    operations.append(f"Create directory: {category_dir}")
            
            # Show file move operations
            for category, category_files in file_categories.items():
                for file_path in category_files:
                    target_path = target_directory / category / file_path.name
                    operations.append(f"Move {file_path} → {target_path}")
                    
                    if target_path.exists():
                        potential_conflicts.append(f"Target exists: {target_path}")
            
            return PreviewResult(
                operations=operations,
                estimated_changes=len(files) + len(file_categories),
                potential_conflicts=potential_conflicts
            )
            
        except Exception as e:
            return PreviewResult(
                operations=[],
                estimated_changes=0,
                warnings=[f"Error generating preview: {str(e)}"]
            )
    
    def categorize_files(self, directory: Path) -> Dict[str, List[Path]]:
        """Categorize files in a directory by their extensions."""
        files = self.fs_utils.scan_directory(directory, recursive=False)
        categories = defaultdict(list)
        
        for file_path in files:
            category = self.fs_utils.get_file_category(file_path)
            categories[category].append(file_path)
        
        return dict(categories)
    
    def create_category_directories(self, base_path: Path, categories: Set[str]) -> Set[str]:
        """Create directories for each category."""
        created_categories = set()
        
        for category in categories:
            category_path = base_path / category
            try:
                category_path.mkdir(parents=True, exist_ok=True)
                created_categories.add(category)
            except Exception as e:
                print(f"Error creating directory {category_path}: {e}")
        
        return created_categories
    
    def move_files_to_categories(self, file_mapping: Dict[str, List[Path]], 
                               target_directory: Path) -> tuple[int, List[str]]:
        """Move files to their respective category directories."""
        files_moved = 0
        errors = []
        
        for category, files in file_mapping.items():
            category_dir = target_directory / category
            
            for file_path in files:
                try:
                    target_path = category_dir / file_path.name
                    
                    # Handle conflicts by ensuring unique filename
                    if target_path.exists():
                        target_path = self.fs_utils.ensure_unique_filename(target_path)
                    
                    # Move the file
                    if self.fs_utils.safe_move(file_path, target_path):
                        files_moved += 1
                    else:
                        errors.append(f"Failed to move {file_path} to {target_path}")
                        
                except Exception as e:
                    errors.append(f"Error moving {file_path}: {str(e)}")
        
        return files_moved, errors
    
    def get_configuration_schema(self) -> Dict[str, Any]:
        """Get configuration schema for file organization."""
        return {
            "source_directory": {
                "type": "string",
                "required": True,
                "description": "Directory to organize files from"
            },
            "target_directory": {
                "type": "string", 
                "required": False,
                "description": "Directory to organize files into (defaults to source_directory)"
            },
            "recursive": {
                "type": "boolean",
                "required": False,
                "default": False,
                "description": "Whether to organize files recursively in subdirectories"
            },
            "backup_files": {
                "type": "boolean",
                "required": False,
                "default": True,
                "description": "Whether to create backups before moving files"
            }
        }
    
    def validate_options(self, options: Dict[str, Any]) -> List[str]:
        """Validate file organization options."""
        errors = []
        
        # Check required options
        if "source_directory" not in options:
            errors.append("source_directory is required")
        else:
            source_dir = Path(options["source_directory"])
            if not source_dir.exists():
                errors.append(f"Source directory does not exist: {source_dir}")
            elif not source_dir.is_dir():
                errors.append(f"Source path is not a directory: {source_dir}")
        
        # Validate target directory if provided
        if "target_directory" in options:
            target_dir = Path(options["target_directory"])
            if target_dir.exists() and not target_dir.is_dir():
                errors.append(f"Target path is not a directory: {target_dir}")
        
        # Validate boolean options
        for bool_option in ["recursive", "backup_files"]:
            if bool_option in options and not isinstance(options[bool_option], bool):
                errors.append(f"{bool_option} must be a boolean value")
        
        return errors
    
    def get_organization_summary(self, result: TaskResult) -> str:
        """Generate a human-readable summary of the organization operation."""
        if not result.success:
            return f"Organization failed: {result.message}"
        
        details = result.details
        summary_lines = [
            f"Successfully organized {result.files_processed} files",
            f"Created {len(details.get('categories_created', []))} categories",
            f"Processing time: {result.execution_time:.2f} seconds"
        ]
        
        if details.get("files_by_category"):
            summary_lines.append("\nFiles by category:")
            for category, count in details["files_by_category"].items():
                summary_lines.append(f"  {category}: {count} files")
        
        if result.errors:
            summary_lines.append(f"\nWarnings/Errors ({len(result.errors)}):")
            for error in result.errors[:5]:  # Show first 5 errors
                summary_lines.append(f"  - {error}")
            if len(result.errors) > 5:
                summary_lines.append(f"  ... and {len(result.errors) - 5} more")
        
        return "\n".join(summary_lines)
    
    def generate_detailed_report(self, result: TaskResult, options: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a detailed report of the organization operation."""
        report = {
            "operation": "file_organization",
            "timestamp": time.time(),
            "success": result.success,
            "execution_time": result.execution_time,
            "source_directory": str(options["source_directory"]),
            "target_directory": str(options.get("target_directory", options["source_directory"])),
            "recursive": options.get("recursive", False),
            "files_processed": result.files_processed,
            "categories_created": result.details.get("categories_created", []),
            "files_by_category": result.details.get("files_by_category", {}),
            "total_files_found": result.details.get("total_files", 0),
            "errors": result.errors,
            "warnings": []
        }
        
        # Add performance metrics
        if result.files_processed > 0 and result.execution_time > 0:
            report["files_per_second"] = round(result.files_processed / result.execution_time, 2)
        
        # Add space usage information
        try:
            source_dir = Path(options["source_directory"])
            target_dir = Path(options.get("target_directory", source_dir))
            
            if source_dir.exists():
                report["source_directory_size"] = self._get_directory_size(source_dir)
            
            if target_dir.exists() and target_dir != source_dir:
                report["target_directory_size"] = self._get_directory_size(target_dir)
                
        except Exception as e:
            report["warnings"].append(f"Could not calculate directory sizes: {e}")
        
        return report
    
    def _get_directory_size(self, directory: Path) -> int:
        """Calculate total size of files in a directory."""
        total_size = 0
        try:
            for file_path in directory.rglob("*"):
                if file_path.is_file():
                    total_size += file_path.stat().st_size
        except Exception:
            pass
        return total_size
    
    def export_report(self, report: Dict[str, Any], output_file: Path) -> bool:
        """Export organization report to a file."""
        try:
            import json
            with open(output_file, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            return True
        except Exception as e:
            print(f"Error exporting report: {e}")
            return False
    
    def get_organization_statistics(self, source_directory: Path) -> Dict[str, Any]:
        """Get statistics about files in a directory before organization."""
        try:
            files = self.fs_utils.scan_directory(source_directory, recursive=True)
            categories = self.categorize_files(source_directory)
            
            total_size = 0
            file_types = {}
            
            for file_path in files:
                try:
                    size = file_path.stat().st_size
                    total_size += size
                    
                    extension = file_path.suffix.lower()
                    if extension not in file_types:
                        file_types[extension] = {"count": 0, "size": 0}
                    file_types[extension]["count"] += 1
                    file_types[extension]["size"] += size
                    
                except Exception:
                    continue
            
            return {
                "total_files": len(files),
                "total_size_mb": round(total_size / (1024 * 1024), 2),
                "categories": {cat: len(files) for cat, files in categories.items()},
                "file_types": file_types,
                "largest_files": self._get_largest_files(files, limit=10),
                "directory_depth": self._get_max_directory_depth(source_directory)
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def _get_largest_files(self, files: List[Path], limit: int = 10) -> List[Dict[str, Any]]:
        """Get the largest files in the directory."""
        try:
            file_sizes = []
            for file_path in files:
                try:
                    size = file_path.stat().st_size
                    file_sizes.append({
                        "path": str(file_path),
                        "size": size,
                        "size_mb": round(size / (1024 * 1024), 2)
                    })
                except Exception:
                    continue
            
            # Sort by size and return top files
            file_sizes.sort(key=lambda x: x["size"], reverse=True)
            return file_sizes[:limit]
            
        except Exception:
            return []
    
    def _get_max_directory_depth(self, directory: Path) -> int:
        """Calculate the maximum directory depth."""
        try:
            max_depth = 0
            for item in directory.rglob("*"):
                if item.is_dir():
                    depth = len(item.relative_to(directory).parts)
                    max_depth = max(max_depth, depth)
            return max_depth
        except Exception:
            return 0