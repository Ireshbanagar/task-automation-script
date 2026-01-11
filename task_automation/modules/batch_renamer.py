"""Batch file renaming module with pattern support."""

import re
import time
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

from ..core.interfaces import TaskModule, TaskResult, PreviewResult
from ..utils.filesystem import FileSystemUtils
from ..utils.safety import SafetyManager


class BatchRenamer(TaskModule):
    """Module for batch renaming files using patterns."""
    
    def __init__(self, fs_utils: FileSystemUtils, safety_manager: SafetyManager):
        self.fs_utils = fs_utils
        self.safety_manager = safety_manager
        
        # Define supported pattern variables
        self.pattern_variables = {
            "{name}": "Original filename without extension",
            "{ext}": "File extension (with dot)",
            "{counter}": "Sequential number starting from 1",
            "{counter:03d}": "Zero-padded counter (e.g., 001, 002)",
            "{date}": "Current date (YYYY-MM-DD)",
            "{time}": "Current time (HH-MM-SS)",
            "{size}": "File size in bytes",
            "{size_mb}": "File size in MB",
            "{category}": "File category based on extension"
        }
    
    def execute(self, options: Dict[str, Any]) -> TaskResult:
        """Execute batch renaming task."""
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
            pattern = options["pattern"]
            file_filter = options.get("file_filter", "*")
            
            # Find files to rename
            files = self._find_files_to_rename(source_directory, file_filter)
            if not files:
                return TaskResult(
                    success=True,
                    message="No files found to rename",
                    files_processed=0,
                    execution_time=time.time() - start_time
                )
            
            # Generate new names
            name_mapping = self.generate_new_names(files, pattern)
            
            # Resolve naming conflicts
            resolved_mapping = self.resolve_naming_conflicts(name_mapping)
            
            # Perform renaming
            renamed_count, conflicts_resolved, errors = self._perform_renaming(resolved_mapping)
            
            execution_time = time.time() - start_time
            
            return TaskResult(
                success=len(errors) == 0,
                message=f"Renamed {renamed_count} files, resolved {conflicts_resolved} conflicts",
                files_processed=renamed_count,
                errors=errors,
                execution_time=execution_time,
                details={
                    "pattern_used": pattern,
                    "conflicts_resolved": conflicts_resolved,
                    "total_files": len(files),
                    "name_mapping": {str(k): str(v) for k, v in resolved_mapping.items()}
                }
            )
            
        except Exception as e:
            return TaskResult(
                success=False,
                message=f"Error during batch renaming: {str(e)}",
                files_processed=0,
                errors=[str(e)],
                execution_time=time.time() - start_time
            )
    
    def preview(self, options: Dict[str, Any]) -> PreviewResult:
        """Preview what the batch renaming would do."""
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
            pattern = options["pattern"]
            file_filter = options.get("file_filter", "*")
            
            # Find files to rename
            files = self._find_files_to_rename(source_directory, file_filter)
            
            if not files:
                return PreviewResult(
                    operations=["No files found to rename"],
                    estimated_changes=0
                )
            
            # Generate new names
            name_mapping = self.generate_new_names(files, pattern)
            resolved_mapping = self.resolve_naming_conflicts(name_mapping)
            
            # Generate preview operations
            operations = []
            potential_conflicts = []
            
            for old_path, new_path in resolved_mapping.items():
                if old_path.name != new_path.name:
                    operations.append(f"Rename {old_path.name} → {new_path.name}")
                    
                    if new_path.exists():
                        potential_conflicts.append(f"Target exists: {new_path}")
            
            return PreviewResult(
                operations=operations,
                estimated_changes=len([op for op in operations if "Rename" in op]),
                potential_conflicts=potential_conflicts
            )
            
        except Exception as e:
            return PreviewResult(
                operations=[],
                estimated_changes=0,
                warnings=[f"Error generating preview: {str(e)}"]
            )
    
    def validate_pattern(self, pattern: str) -> bool:
        """Validate that a naming pattern is syntactically correct."""
        if not pattern or not pattern.strip():
            return False
        
        try:
            # Check for balanced braces
            open_braces = pattern.count('{')
            close_braces = pattern.count('}')
            if open_braces != close_braces:
                return False
            
            # Extract all pattern variables
            variables = re.findall(r'\{[^}]+\}', pattern)
            
            # Validate each variable
            for var in variables:
                if not self._is_valid_pattern_variable(var):
                    return False
            
            # Check for invalid characters in the pattern
            invalid_chars = '<>:"|?*'
            for char in invalid_chars:
                if char in pattern.replace('{', '').replace('}', ''):
                    return False
            
            return True
            
        except Exception:
            return False
    
    def _is_valid_pattern_variable(self, variable: str) -> bool:
        """Check if a pattern variable is valid."""
        # Basic variables
        basic_vars = ["{name}", "{ext}", "{counter}", "{date}", "{time}", 
                     "{size}", "{size_mb}", "{category}"]
        
        if variable in basic_vars:
            return True
        
        # Counter with format specifier
        counter_pattern = r'^\{counter:\d+d\}$'
        if re.match(counter_pattern, variable):
            return True
        
        return False
    
    def generate_new_names(self, files: List[Path], pattern: str) -> Dict[Path, Path]:
        """Generate new names for files based on the pattern."""
        name_mapping = {}
        current_time = datetime.now()
        
        for i, file_path in enumerate(files, 1):
            try:
                new_name = pattern
                
                # Replace pattern variables
                new_name = new_name.replace("{name}", file_path.stem)
                new_name = new_name.replace("{ext}", file_path.suffix)
                new_name = new_name.replace("{counter}", str(i))
                new_name = new_name.replace("{date}", current_time.strftime("%Y-%m-%d"))
                new_name = new_name.replace("{time}", current_time.strftime("%H-%M-%S"))
                new_name = new_name.replace("{category}", self.fs_utils.get_file_category(file_path))
                
                # Handle file size
                try:
                    file_size = file_path.stat().st_size
                    new_name = new_name.replace("{size}", str(file_size))
                    new_name = new_name.replace("{size_mb}", str(round(file_size / (1024 * 1024), 2)))
                except Exception:
                    new_name = new_name.replace("{size}", "0")
                    new_name = new_name.replace("{size_mb}", "0")
                
                # Handle formatted counter
                counter_matches = re.findall(r'\{counter:(\d+)d\}', new_name)
                for match in counter_matches:
                    width = int(match)
                    formatted_counter = f"{i:0{width}d}"
                    new_name = new_name.replace(f"{{counter:{match}d}}", formatted_counter)
                
                # Ensure the new name has an extension if the original had one
                if file_path.suffix and not new_name.endswith(file_path.suffix):
                    if not any(new_name.endswith(ext) for ext in ['.txt', '.jpg', '.png', '.pdf']):
                        new_name += file_path.suffix
                
                new_path = file_path.parent / new_name
                name_mapping[file_path] = new_path
                
            except Exception as e:
                print(f"Error generating name for {file_path}: {e}")
                name_mapping[file_path] = file_path  # Keep original name on error
        
        return name_mapping
    
    def resolve_naming_conflicts(self, name_mapping: Dict[Path, Path]) -> Dict[Path, Path]:
        """Resolve naming conflicts by appending numbers to duplicate names."""
        resolved_mapping = {}
        used_names = set()
        
        for old_path, new_path in name_mapping.items():
            original_new_path = new_path
            counter = 1
            
            # Find a unique name
            while new_path in used_names or (new_path.exists() and new_path != old_path):
                stem = original_new_path.stem
                suffix = original_new_path.suffix
                new_name = f"{stem}_{counter}{suffix}"
                new_path = original_new_path.parent / new_name
                counter += 1
            
            used_names.add(new_path)
            resolved_mapping[old_path] = new_path
        
        return resolved_mapping
    
    def _find_files_to_rename(self, directory: Path, file_filter: str) -> List[Path]:
        """Find files matching the filter pattern."""
        try:
            # Handle None or empty filter as "*" (all files)
            if file_filter is None or file_filter == "*":
                return self.fs_utils.scan_directory(directory, recursive=False)
            else:
                # Handle specific file extensions or patterns
                files = []
                for file_path in directory.iterdir():
                    if file_path.is_file():
                        if file_filter.startswith("*."):
                            # Extension filter
                            if file_path.suffix.lower() == file_filter[1:].lower():
                                files.append(file_path)
                        elif file_filter in file_path.name:
                            # Name contains filter
                            files.append(file_path)
                return sorted(files)
        except Exception:
            return []
    
    def _perform_renaming(self, name_mapping: Dict[Path, Path]) -> tuple[int, int, List[str]]:
        """Perform the actual file renaming."""
        renamed_count = 0
        conflicts_resolved = 0
        errors = []
        
        for old_path, new_path in name_mapping.items():
            try:
                if old_path == new_path:
                    continue  # No change needed
                
                # Check if this resolves a conflict
                if "_" in new_path.stem and new_path.stem.split("_")[-1].isdigit():
                    conflicts_resolved += 1
                
                # Create backup if enabled
                if self.safety_manager and self.safety_manager.backup_enabled:
                    self.safety_manager.create_backup(old_path)
                
                # Rename the file
                old_path.rename(new_path)
                renamed_count += 1
                
            except Exception as e:
                errors.append(f"Failed to rename {old_path.name}: {str(e)}")
        
        return renamed_count, conflicts_resolved, errors
    
    def get_configuration_schema(self) -> Dict[str, Any]:
        """Get configuration schema for batch renaming."""
        return {
            "source_directory": {
                "type": "string",
                "required": True,
                "description": "Directory containing files to rename"
            },
            "pattern": {
                "type": "string",
                "required": True,
                "description": "Naming pattern using variables like {name}, {counter}, {date}"
            },
            "file_filter": {
                "type": "string",
                "required": False,
                "default": "*",
                "description": "Filter for files to rename (e.g., '*.jpg', '*photo*')"
            }
        }
    
    def validate_options(self, options: Dict[str, Any]) -> List[str]:
        """Validate batch renaming options."""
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
        
        if "pattern" not in options:
            errors.append("pattern is required")
        else:
            pattern = options["pattern"]
            if not self.validate_pattern(pattern):
                errors.append(f"Invalid naming pattern: {pattern}")
        
        return errors
    
    def get_pattern_help(self) -> str:
        """Get help text for pattern variables."""
        help_lines = ["Available pattern variables:"]
        for var, description in self.pattern_variables.items():
            help_lines.append(f"  {var}: {description}")
        
        help_lines.extend([
            "",
            "Examples:",
            "  '{name}_{counter:03d}' → photo_001.jpg, photo_002.jpg",
            "  '{date}_{name}' → 2024-01-15_vacation.jpg",
            "  'IMG_{counter}_{size_mb}MB' → IMG_1_2.5MB.jpg"
        ])
        
        return "\n".join(help_lines)
    
    def resolve_naming_conflicts_advanced(self, name_mapping: Dict[Path, Path], 
                                        strategy: str = "append_number") -> Dict[Path, Path]:
        """Resolve naming conflicts using different strategies."""
        resolved_mapping = {}
        used_names = set()
        
        for old_path, new_path in name_mapping.items():
            original_new_path = new_path
            
            # Find a unique name using the specified strategy
            if new_path in used_names or (new_path.exists() and new_path != old_path):
                if strategy == "append_number":
                    new_path = self._resolve_with_number(original_new_path, used_names, old_path)
                elif strategy == "append_timestamp":
                    new_path = self._resolve_with_timestamp(original_new_path, used_names, old_path)
                elif strategy == "prepend_number":
                    new_path = self._resolve_with_prepend_number(original_new_path, used_names, old_path)
                else:
                    # Default to append_number
                    new_path = self._resolve_with_number(original_new_path, used_names, old_path)
            
            used_names.add(new_path)
            resolved_mapping[old_path] = new_path
        
        return resolved_mapping
    
    def _resolve_with_number(self, new_path: Path, used_names: set, old_path: Path) -> Path:
        """Resolve conflict by appending a number."""
        counter = 1
        original_new_path = new_path
        
        while new_path in used_names or (new_path.exists() and new_path != old_path):
            stem = original_new_path.stem
            suffix = original_new_path.suffix
            new_name = f"{stem}_{counter}{suffix}"
            new_path = original_new_path.parent / new_name
            counter += 1
            
            # Prevent infinite loops
            if counter > 9999:
                break
        
        return new_path
    
    def _resolve_with_timestamp(self, new_path: Path, used_names: set, old_path: Path) -> Path:
        """Resolve conflict by appending a timestamp."""
        if new_path in used_names or (new_path.exists() and new_path != old_path):
            timestamp = datetime.now().strftime("%H%M%S")
            stem = new_path.stem
            suffix = new_path.suffix
            new_name = f"{stem}_{timestamp}{suffix}"
            new_path = new_path.parent / new_name
            
            # If still conflicts, fall back to number
            if new_path in used_names or (new_path.exists() and new_path != old_path):
                return self._resolve_with_number(new_path, used_names, old_path)
        
        return new_path
    
    def _resolve_with_prepend_number(self, new_path: Path, used_names: set, old_path: Path) -> Path:
        """Resolve conflict by prepending a number."""
        counter = 1
        original_new_path = new_path
        
        while new_path in used_names or (new_path.exists() and new_path != old_path):
            stem = original_new_path.stem
            suffix = original_new_path.suffix
            new_name = f"{counter}_{stem}{suffix}"
            new_path = original_new_path.parent / new_name
            counter += 1
            
            # Prevent infinite loops
            if counter > 9999:
                break
        
        return new_path
    
    def validate_rename_safety(self, name_mapping: Dict[Path, Path]) -> List[str]:
        """Validate that the renaming operation is safe to perform."""
        warnings = []
        
        # Check for potential data loss
        extensions_changing = []
        for old_path, new_path in name_mapping.items():
            if old_path.suffix != new_path.suffix:
                extensions_changing.append(f"{old_path.name} → {new_path.name}")
        
        if extensions_changing:
            warnings.append(f"Extension changes detected for {len(extensions_changing)} files")
        
        # Check for case-only changes on case-insensitive filesystems
        case_only_changes = []
        for old_path, new_path in name_mapping.items():
            if old_path.name.lower() == new_path.name.lower() and old_path.name != new_path.name:
                case_only_changes.append(f"{old_path.name} → {new_path.name}")
        
        if case_only_changes:
            warnings.append(f"Case-only changes detected for {len(case_only_changes)} files")
        
        # Check for very long filenames
        long_names = []
        for old_path, new_path in name_mapping.items():
            if len(new_path.name) > 255:  # Most filesystems limit to 255 characters
                long_names.append(new_path.name)
        
        if long_names:
            warnings.append(f"Very long filenames detected: {len(long_names)} files")
        
        return warnings
    
    def get_renaming_statistics(self, name_mapping: Dict[Path, Path]) -> Dict[str, Any]:
        """Get statistics about the renaming operation."""
        stats = {
            "total_files": len(name_mapping),
            "files_to_rename": 0,
            "conflicts_detected": 0,
            "extension_changes": 0,
            "case_only_changes": 0,
            "average_name_length_before": 0,
            "average_name_length_after": 0
        }
        
        name_lengths_before = []
        name_lengths_after = []
        
        for old_path, new_path in name_mapping.items():
            name_lengths_before.append(len(old_path.name))
            name_lengths_after.append(len(new_path.name))
            
            if old_path.name != new_path.name:
                stats["files_to_rename"] += 1
            
            if old_path.suffix != new_path.suffix:
                stats["extension_changes"] += 1
            
            if old_path.name.lower() == new_path.name.lower() and old_path.name != new_path.name:
                stats["case_only_changes"] += 1
            
            # Check for conflict resolution (indicated by _number suffix)
            if "_" in new_path.stem and new_path.stem.split("_")[-1].isdigit():
                stats["conflicts_detected"] += 1
        
        if name_lengths_before:
            stats["average_name_length_before"] = round(sum(name_lengths_before) / len(name_lengths_before), 1)
        
        if name_lengths_after:
            stats["average_name_length_after"] = round(sum(name_lengths_after) / len(name_lengths_after), 1)
        
        return stats
     
    def generate_renaming_summary(self, result: TaskResult) -> str:
        """Generate a human-readable summary of the renaming operation."""
        if not result.success:
            return f"Renaming failed: {result.message}"
        
        details = result.details
        summary_lines = [
            f"Successfully renamed {result.files_processed} files",
            f"Resolved {d44444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444444dddetails.get('conflicts_resolved', 0)} naming conflicts",
            f"Processing time: {result.execution_time:.2f} seconds"
        ]
        
        if details.get("pattern_used"):
            summary_lines.append(f"Pattern used: {details['pattern_used']}")
        
        if result.files_processed > 0 and result.execution_time > 0:
            rate = round(result.files_processed / result.execution_time, 1)
            summary_lines.append(f"Renaming rate: {rate} files/second")
        
        if result.errors:
            summary_lines.append(f"\nErrors ({len(result.errors)}):")
            for error in result.errors[:3]:  # Show first 3 errors
                summary_lines.append(f"  - {error}")
            if len(result.errors) > 3:
                summary_lines.append(f"  ... and {len(result.errors) - 3} more")
        
        return "\n".join(summary_lines)
    
    def generate_detailed_renaming_report(self, result: TaskResult, options: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a detailed report of the renaming operation."""
        report = {
            "operation": "batch_renaming",
            "timestamp": time.time(),
            "success": result.success,
            "execution_time": result.execution_time,
            "source_directory": str(options["source_directory"]),
            "pattern": options["pattern"],
            "file_filter": options.get("file_filter", "*"),
            "files_processed": result.files_processed,
            "conflicts_resolved": result.details.get("conflicts_resolved", 0),
            "total_files_found": result.details.get("total_files", 0),
            "errors": result.errors,
            "name_changes": result.details.get("name_mapping", {})
        }
        
        # Add performance metrics
        if result.files_processed > 0 and result.execution_time > 0:
            report["files_per_second"] = round(result.files_processed / result.execution_time, 2)
        
        # Add pattern analysis
        pattern = options["pattern"]
        report["pattern_analysis"] = {
            "variables_used": re.findall(r'\{[^}]+\}', pattern),
            "has_counter": "{counter" in pattern,
            "has_date": "{date}" in pattern,
            "has_time": "{time}" in pattern,
            "preserves_extension": "{ext}" in pattern or not pattern.endswith("}"),
            "complexity_score": self._calculate_pattern_complexity(pattern)
        }
        
        return report
    
    def _calculate_pattern_complexity(self, pattern: str) -> int:
        """Calculate a complexity score for the pattern."""
        score = 0
        
        # Base score for having a pattern
        score = 1
        
        # Add points for each variable type
        variables = re.findall(r'\{[^}]+\}', pattern)
        score += len(set(variables))
        
        # Add points for formatting (like counter:03d)
        if re.search(r'\{counter:\d+d\}', pattern):
            score += 2
        
        # Add points for static text
        static_parts = re.split(r'\{[^}]+\}', pattern)
        non_empty_static = [part for part in static_parts if part.strip()]
        score += len(non_empty_static)
        
        return min(score, 10)  # Cap at 10
    
    def export_renaming_log(self, name_mapping: Dict[Path, Path], output_file: Path) -> bool:
        """Export a log of all renaming operations."""
        try:
            log_entries = []
            
            for old_path, new_path in name_mapping.items():
                if old_path.name != new_path.name:
                    log_entries.append({
                        "timestamp": datetime.now().isoformat(),
                        "old_name": old_path.name,
                        "new_name": new_path.name,
                        "directory": str(old_path.parent),
                        "extension_changed": old_path.suffix != new_path.suffix,
                        "conflict_resolved": "_" in new_path.stem and new_path.stem.split("_")[-1].isdigit()
                    })
            
            import json
            with open(output_file, 'w') as f:
                json.dump(log_entries, f, indent=2)
            
            return True
        except Exception as e:
            print(f"Error exporting renaming log: {e}")
            return False
    
    def get_pattern_usage_statistics(self, pattern: str, files: List[Path]) -> Dict[str, Any]:
        """Get statistics about how the pattern would be applied to files."""
        stats = {
            "pattern": pattern,
            "total_files": len(files),
            "variables_used": [],
            "estimated_uniqueness": 0,
            "potential_conflicts": 0,
            "extension_preservation": True
        }
        
        # Extract variables from pattern
        variables = re.findall(r'\{[^}]+\}', pattern)
        stats["variables_used"] = list(set(variables))
        
        # Check if extension is preserved
        stats["extension_preservation"] = "{ext}" in pattern or not pattern.endswith("}")
        
        # Estimate uniqueness based on variables
        if "{counter" in pattern:
            stats["estimated_uniqueness"] = 100  # Counter ensures uniqueness
        elif "{time}" in pattern or "{date}" in pattern:
            stats["estimated_uniqueness"] = 95   # Time/date usually unique
        elif "{name}" in pattern:
            stats["estimated_uniqueness"] = 80   # Original names might be unique
        else:
            stats["estimated_uniqueness"] = 20   # Static pattern, likely conflicts
        
        # Estimate potential conflicts
        if stats["estimated_uniqueness"] < 50:
            stats["potential_conflicts"] = int(len(files) * 0.5)
        elif stats["estimated_uniqueness"] < 80:
            stats["potential_conflicts"] = int(len(files) * 0.2)
        else:
            stats["potential_conflicts"] = 0
        
        return stats