"""Main application class for the task automation script."""

import argparse
import sys
import logging
from pathlib import Path
from typing import Optional

from .core.config import ConfigurationManager
from .utils.filesystem import FileSystemUtils
from .utils.safety import SafetyManager
from .utils.logging_config import setup_logging
from .utils.error_handler import ErrorHandler
from .modules.file_organizer import FileOrganizer
from .modules.batch_renamer import BatchRenamer
from .modules.content_processor import ContentProcessor
from .ui.menu import TaskMenu


class AutomationApp:
    """Main application class that coordinates all components."""
    
    def __init__(self):
        # Initialize configuration first
        self.config_manager = ConfigurationManager()
        
        # Set up logging
        log_level = self.config_manager.get_setting("log_level", "INFO")
        self.logging_manager = setup_logging(log_level)
        self.logger = self.logging_manager.get_logger(__name__)
        
        # Initialize error handling
        self.error_handler = ErrorHandler(__name__)
        
        # Initialize core utilities
        self.safety_manager = SafetyManager(self.config_manager)
        self.fs_utils = FileSystemUtils(self.safety_manager)
        
        # Initialize task modules
        self.file_organizer = FileOrganizer(self.fs_utils, self.safety_manager)
        self.batch_renamer = BatchRenamer(self.fs_utils, self.safety_manager)
        self.content_processor = ContentProcessor(self.fs_utils, self.safety_manager)
        
        # Initialize UI
        self.menu = TaskMenu(self.config_manager)
        self.menu.register_module("file_organizer", self.file_organizer)
        self.menu.register_module("batch_renamer", self.batch_renamer)
        self.menu.register_module("content_processor", self.content_processor)
        
        self.logger.info("Task Automation Script initialized successfully")
    
    def run_interactive(self) -> None:
        """Run the application in interactive mode."""
        try:
            self.logger.info("Starting interactive mode")
            self.menu.run()
        except KeyboardInterrupt:
            self.logger.info("Application interrupted by user")
            print("\nApplication interrupted by user.")
        except Exception as e:
            error_msg = self.error_handler.handle_unexpected_error("interactive mode", e)
            print(f"An unexpected error occurred: {error_msg}")
    
    def run_command_line(self, args: argparse.Namespace) -> int:
        """Run the application in command-line mode."""
        try:
            self.logger.info(f"Starting command-line mode with task: {args.task}")
            
            if args.task == "organize":
                return self._run_file_organizer(args)
            elif args.task == "rename":
                return self._run_batch_renamer(args)
            else:
                self.logger.error(f"Unknown task: {args.task}")
                print(f"Unknown task: {args.task}")
                return 1
                
        except Exception as e:
            error_msg = self.error_handler.handle_unexpected_error("command-line mode", e)
            print(f"Error: {error_msg}")
            return 1
    
    def _run_file_organizer(self, args: argparse.Namespace) -> int:
        """Run file organizer from command line."""
        options = {
            "source_directory": args.directory,
            "create_date_folders": getattr(args, 'date_folders', False),
            "backup_files": not getattr(args, 'no_backup', False)
        }
        
        self.logger.info(f"Running file organizer with options: {options}")
        
        if args.preview:
            preview = self.file_organizer.preview(options)
            print("Preview:")
            for operation in preview.operations:
                print(f"  {operation}")
            return 0
        
        result = self.file_organizer.execute(options)
        
        if result.success:
            self.logger.info(f"File organization completed: {result.message}")
            print(f"Success: {result.message}")
            print(f"Files processed: {result.files_processed}")
            return 0
        else:
            self.logger.error(f"File organization failed: {result.message}")
            print(f"Failed: {result.message}")
            for error in result.errors:
                print(f"  Error: {error}")
            return 1
    
    def _run_batch_renamer(self, args: argparse.Namespace) -> int:
        """Run batch renamer from command line."""
        options = {
            "source_directory": args.directory,
            "pattern": args.pattern,
            "file_filter": getattr(args, 'filter', '*')
        }
        
        self.logger.info(f"Running batch renamer with options: {options}")
        
        if args.preview:
            preview = self.batch_renamer.preview(options)
            print("Preview:")
            for operation in preview.operations:
                print(f"  {operation}")
            return 0
        
        result = self.batch_renamer.execute(options)
        
        if result.success:
            self.logger.info(f"Batch renaming completed: {result.message}")
            print(f"Success: {result.message}")
            print(f"Files processed: {result.files_processed}")
            return 0
        else:
            self.logger.error(f"Batch renaming failed: {result.message}")
            print(f"Failed: {result.message}")
            for error in result.errors:
                print(f"  Error: {error}")
            return 1
    
    def run(self, args: Optional[argparse.Namespace] = None) -> int:
        """Main entry point for the application."""
        try:
            if args and hasattr(args, 'task'):
                return self.run_command_line(args)
            else:
                self.run_interactive()
                return 0
        except Exception as e:
            error_msg = self.error_handler.handle_unexpected_error("application startup", e)
            print(f"Failed to start application: {error_msg}")
            return 1
        finally:
            # Log error summary
            error_summary = self.error_handler.get_error_summary()
            if error_summary:
                self.logger.info(f"Error summary: {error_summary}")


def create_argument_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(
        description="Task Automation Script - Automate boring digital tasks",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Interactive mode
  python -m task_automation
  
  # Organize files
  python -m task_automation organize /path/to/directory
  
  # Rename files with pattern
  python -m task_automation rename /path/to/directory --pattern "IMG_{counter:03d}"
  
  # Preview operations
  python -m task_automation organize /path/to/directory --preview
        """
    )
    
    subparsers = parser.add_subparsers(dest='task', help='Available tasks')
    
    # File organization command
    organize_parser = subparsers.add_parser('organize', help='Organize files by type and date')
    organize_parser.add_argument('directory', help='Directory to organize')
    organize_parser.add_argument('--preview', action='store_true', help='Preview changes without executing')
    organize_parser.add_argument('--date-folders', action='store_true', help='Create date-based folders')
    organize_parser.add_argument('--no-backup', action='store_true', help='Disable backup creation')
    
    # Batch renaming command
    rename_parser = subparsers.add_parser('rename', help='Batch rename files using patterns')
    rename_parser.add_argument('directory', help='Directory containing files to rename')
    rename_parser.add_argument('--pattern', required=True, help='Naming pattern (e.g., "IMG_{counter:03d}")')
    rename_parser.add_argument('--filter', help='File filter (e.g., "*.jpg")')
    rename_parser.add_argument('--preview', action='store_true', help='Preview changes without executing')
    
    return parser


def main() -> int:
    """Main entry point for the application."""
    parser = create_argument_parser()
    args = parser.parse_args()
    
    app = AutomationApp()
    return app.run(args)


if __name__ == "__main__":
    sys.exit(main())