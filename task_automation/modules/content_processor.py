"""Content processing module for analyzing and summarizing text files."""

import time
from pathlib import Path
from typing import Dict, List, Any
import re

from ..core.interfaces import TaskModule, TaskResult, PreviewResult
from ..utils.filesystem import FileSystemUtils
from ..utils.safety import SafetyManager


class ContentProcessor(TaskModule):
    """Module for processing and analyzing text content."""
    
    def __init__(self, fs_utils: FileSystemUtils, safety_manager: SafetyManager):
        self.fs_utils = fs_utils
        self.safety_manager = safety_manager
    
    def execute(self, options: Dict[str, Any]) -> TaskResult:
        """Execute content processing task."""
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
            operation = options.get("operation", "summarize")
            file_filter = options.get("file_filter", "*.txt")
            
            # Find files to process
            files = self._find_text_files(source_directory, file_filter)
            
            if not files:
                return TaskResult(
                    success=True,
                    message="No text files found to process",
                    files_processed=0,
                    execution_time=time.time() - start_time
                )
            
            # Process files
            processed_count = 0
            errors = []
            results = []
            
            for file_path in files:
                try:
                    if operation == "summarize":
                        result = self._summarize_file(file_path)
                    elif operation == "analyze":
                        result = self._analyze_file(file_path)
                    elif operation == "extract_keywords":
                        result = self._extract_keywords(file_path)
                    else:
                        errors.append(f"Unknown operation: {operation}")
                        continue
                    
                    if result:
                        results.append(result)
                        processed_count += 1
                        
                except Exception as e:
                    errors.append(f"Error processing {file_path}: {str(e)}")
            
            execution_time = time.time() - start_time
            
            return TaskResult(
                success=len(errors) == 0,
                message=f"Processed {processed_count} files using {operation} operation",
                files_processed=processed_count,
                errors=errors,
                execution_time=execution_time,
                details={
                    "operation": operation,
                    "results": results,
                    "total_files_found": len(files)
                }
            )
            
        except Exception as e:
            return TaskResult(
                success=False,
                message=f"Error during content processing: {str(e)}",
                files_processed=0,
                errors=[str(e)],
                execution_time=time.time() - start_time
            )
    
    def preview(self, options: Dict[str, Any]) -> PreviewResult:
        """Preview what the content processing would do."""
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
            operation = options.get("operation", "summarize")
            file_filter = options.get("file_filter", "*.txt")
            
            # Find files to process
            files = self._find_text_files(source_directory, file_filter)
            
            if not files:
                return PreviewResult(
                    operations=["No text files found to process"],
                    estimated_changes=0
                )
            
            # Generate preview operations
            operations = []
            
            for file_path in files:
                if operation == "summarize":
                    summary_file = file_path.parent / f"{file_path.stem}_summary.txt"
                    operations.append(f"Create summary: {file_path} → {summary_file}")
                elif operation == "analyze":
                    analysis_file = file_path.parent / f"{file_path.stem}_analysis.txt"
                    operations.append(f"Create analysis: {file_path} → {analysis_file}")
                elif operation == "extract_keywords":
                    keywords_file = file_path.parent / f"{file_path.stem}_keywords.txt"
                    operations.append(f"Extract keywords: {file_path} → {keywords_file}")
                else:
                    operations.append(f"Process {file_path} with {operation}")
            
            return PreviewResult(
                operations=operations,
                estimated_changes=len(files),
                potential_conflicts=[],
                warnings=[]
            )
            
        except Exception as e:
            return PreviewResult(
                operations=[],
                estimated_changes=0,
                warnings=[f"Error generating preview: {str(e)}"]
            )
    
    def _find_text_files(self, directory: Path, file_filter: str) -> List[Path]:
        """Find text files matching the filter."""
        files = []
        
        try:
            if file_filter == "*":
                # Find common text file extensions
                text_extensions = [".txt", ".md", ".csv", ".log", ".json", ".xml"]
                for ext in text_extensions:
                    files.extend(directory.glob(f"*{ext}"))
            else:
                files.extend(directory.glob(file_filter))
            
            # Filter to only include files (not directories)
            return [f for f in files if f.is_file()]
            
        except Exception:
            return []
    
    def _summarize_file(self, file_path: Path) -> Dict[str, Any]:
        """Create a summary of a text file."""
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            
            # Basic text analysis
            lines = content.split('\n')
            words = content.split()
            sentences = re.split(r'[.!?]+', content)
            
            # Extract first few sentences as summary
            summary_sentences = [s.strip() for s in sentences[:3] if s.strip()]
            summary = '. '.join(summary_sentences)
            if summary and not summary.endswith('.'):
                summary += '.'
            
            # Create summary file
            summary_file = file_path.parent / f"{file_path.stem}_summary.txt"
            summary_content = f"""Summary of {file_path.name}
Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}

Statistics:
- Lines: {len(lines)}
- Words: {len(words)}
- Characters: {len(content)}
- Sentences: {len([s for s in sentences if s.strip()])}

Summary:
{summary}

File: {file_path}
"""
            
            summary_file.write_text(summary_content)
            
            return {
                "file": str(file_path),
                "operation": "summarize",
                "output_file": str(summary_file),
                "statistics": {
                    "lines": len(lines),
                    "words": len(words),
                    "characters": len(content),
                    "sentences": len([s for s in sentences if s.strip()])
                }
            }
            
        except Exception as e:
            raise Exception(f"Failed to summarize {file_path}: {e}")
    
    def _analyze_file(self, file_path: Path) -> Dict[str, Any]:
        """Analyze a text file for patterns and structure."""
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            
            # Basic analysis
            lines = content.split('\n')
            words = content.split()
            
            # Word frequency (top 10)
            word_freq = {}
            for word in words:
                word = re.sub(r'[^\w]', '', word.lower())
                if len(word) > 3:  # Skip short words
                    word_freq[word] = word_freq.get(word, 0) + 1
            
            top_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:10]
            
            # Line length analysis
            line_lengths = [len(line) for line in lines]
            avg_line_length = sum(line_lengths) / len(line_lengths) if line_lengths else 0
            
            # Create analysis file
            analysis_file = file_path.parent / f"{file_path.stem}_analysis.txt"
            analysis_content = f"""Analysis of {file_path.name}
Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}

File Statistics:
- Total lines: {len(lines)}
- Non-empty lines: {len([l for l in lines if l.strip()])}
- Total words: {len(words)}
- Unique words: {len(set(words))}
- Average line length: {avg_line_length:.1f} characters

Top Words:
{chr(10).join([f"  {word}: {count}" for word, count in top_words])}

Structure Analysis:
- Longest line: {max(line_lengths) if line_lengths else 0} characters
- Shortest line: {min(line_lengths) if line_lengths else 0} characters
- Empty lines: {len([l for l in lines if not l.strip()])}

File: {file_path}
"""
            
            analysis_file.write_text(analysis_content)
            
            return {
                "file": str(file_path),
                "operation": "analyze",
                "output_file": str(analysis_file),
                "top_words": top_words,
                "statistics": {
                    "lines": len(lines),
                    "words": len(words),
                    "unique_words": len(set(words)),
                    "avg_line_length": avg_line_length
                }
            }
            
        except Exception as e:
            raise Exception(f"Failed to analyze {file_path}: {e}")
    
    def _extract_keywords(self, file_path: Path) -> Dict[str, Any]:
        """Extract keywords from a text file."""
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            
            # Simple keyword extraction
            words = re.findall(r'\b[a-zA-Z]{4,}\b', content.lower())
            
            # Common stop words to exclude
            stop_words = {
                'this', 'that', 'with', 'have', 'will', 'from', 'they', 'been',
                'were', 'said', 'each', 'which', 'their', 'time', 'would', 'there',
                'could', 'other', 'after', 'first', 'well', 'also', 'where', 'much'
            }
            
            # Filter and count words
            word_freq = {}
            for word in words:
                if word not in stop_words and len(word) > 3:
                    word_freq[word] = word_freq.get(word, 0) + 1
            
            # Get top keywords
            keywords = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:20]
            
            # Create keywords file
            keywords_file = file_path.parent / f"{file_path.stem}_keywords.txt"
            keywords_content = f"""Keywords extracted from {file_path.name}
Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}

Top Keywords (frequency):
{chr(10).join([f"  {word}: {count}" for word, count in keywords])}

Total unique keywords: {len(word_freq)}
Total words processed: {len(words)}

File: {file_path}
"""
            
            keywords_file.write_text(keywords_content)
            
            return {
                "file": str(file_path),
                "operation": "extract_keywords",
                "output_file": str(keywords_file),
                "keywords": keywords,
                "total_keywords": len(word_freq)
            }
            
        except Exception as e:
            raise Exception(f"Failed to extract keywords from {file_path}: {e}")
    
    def get_configuration_schema(self) -> Dict[str, Any]:
        """Get configuration schema for content processing."""
        return {
            "source_directory": {
                "type": "string",
                "required": True,
                "description": "Directory containing text files to process"
            },
            "operation": {
                "type": "string",
                "required": False,
                "default": "summarize",
                "options": ["summarize", "analyze", "extract_keywords"],
                "description": "Type of content processing operation"
            },
            "file_filter": {
                "type": "string",
                "required": False,
                "default": "*.txt",
                "description": "File pattern to match (e.g., '*.txt', 'report_*')"
            },
            "output_directory": {
                "type": "string",
                "required": False,
                "description": "Directory for output files (defaults to source directory)"
            }
        }
    
    def validate_options(self, options: Dict[str, Any]) -> List[str]:
        """Validate content processing options."""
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
        
        # Validate operation
        valid_operations = ["summarize", "analyze", "extract_keywords"]
        operation = options.get("operation", "summarize")
        if operation not in valid_operations:
            errors.append(f"Invalid operation: {operation}. Must be one of: {valid_operations}")
        
        # Validate file filter
        file_filter = options.get("file_filter", "*.txt")
        if not file_filter or not file_filter.strip():
            errors.append("file_filter cannot be empty")
        
        return errors