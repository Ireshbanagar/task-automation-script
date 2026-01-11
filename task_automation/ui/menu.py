"""Interactive menu system for task selection."""

import sys
from typing import Dict, Any, Optional, List

from ..core.interfaces import TaskModule, TaskResult
from ..core.config import ConfigurationManager


class TaskMenu:
    """Interactive menu for selecting and executing automation tasks."""
    
    def __init__(self, config_manager: ConfigurationManager):
        self.config_manager = config_manager
        self.modules = {}
        
        # Menu options
        self.menu_options = {
            "1": {
                "title": "File Organization",
                "description": "Organize files by type and date",
                "module": "file_organizer"
            },
            "2": {
                "title": "Batch File Renaming", 
                "description": "Rename multiple files using patterns",
                "module": "batch_renamer"
            },
            "3": {
                "title": "Content Processing",
                "description": "Analyze and summarize text files", 
                "module": "content_processor"
            },
            "q": {
                "title": "Quit",
                "description": "Exit the application",
                "module": None
            }
        }
    
    def register_module(self, name: str, module: TaskModule) -> None:
        """Register a task module."""
        self.modules[name] = module
    
    def display_main_menu(self) -> None:
        """Display the main menu options."""
        print("\n" + "=" * 60)
        print("           TASK AUTOMATION SCRIPT")
        print("=" * 60)
        print()
        
        for key, option in self.menu_options.items():
            print(f"  {key}. {option['title']}")
            print(f"     {option['description']}")
            print()
        
        print("-" * 60)
    
    def get_user_choice(self) -> str:
        """Get and validate user menu choice."""
        while True:
            try:
                choice = input("Select an option (1-3, q): ").strip().lower()
                
                if choice in self.menu_options:
                    return choice
                else:
                    print(f"Invalid choice '{choice}'. Please select from the available options.")
                    
            except (EOFError, KeyboardInterrupt):
                print("\nExiting...")
                return "q"
    
    def handle_task_selection(self, choice: str) -> bool:
        """Handle the selected task and return whether to continue."""
        option = self.menu_options[choice]
        
        if choice == "q":
            print("\nThank you for using Task Automation Script!")
            return False
        
        # Execute task module
        module_name = option["module"]
        if module_name and module_name in self.modules:
            self._execute_task_module(module_name, option["title"])
        
        return True
    
    def _execute_task_module(self, module_name: str, task_title: str) -> None:
        """Execute a specific task module."""
        module = self.modules[module_name]
        
        print(f"\n--- {task_title} ---")
        
        try:
            # Get task options from user
            options = self._get_task_options(module)
            
            if options is None:
                print("Task cancelled.")
                return
            
            # Show preview if enabled
            if self.config_manager.get_setting("preview_mode", True):
                preview = module.preview(options)
                self._display_preview(preview)
                
                if not self._confirm_execution():
                    print("Task cancelled.")
                    return
            
            # Execute the task
            print("Executing task...")
            result = module.execute(options)
            
            # Display results
            self._display_task_result(result)
            
        except Exception as e:
            print(f"Error executing task: {str(e)}")
        
        input("\nPress Enter to continue...")
    
    def _get_task_options(self, module: TaskModule) -> Optional[Dict[str, Any]]:
        """Get task options from user input."""
        schema = module.get_configuration_schema()
        options = {}
        
        print("Please provide the following information:")
        print()
        
        for field_name, field_info in schema.items():
            if field_info.get("required", False):
                value = self._get_required_field(field_name, field_info)
                if value is None:
                    return None
                options[field_name] = value
            else:
                value = self._get_optional_field(field_name, field_info)
                if value is not None:
                    options[field_name] = value
        
        return options
    
    def _get_required_field(self, field_name: str, field_info: Dict[str, Any]) -> Optional[Any]:
        """Get a required field value from user."""
        description = field_info.get("description", field_name)
        field_type = field_info.get("type", "string")
        
        while True:
            try:
                value = input(f"{description}: ").strip()
                
                if not value:
                    print("This field is required. Please provide a value.")
                    continue
                
                if field_type == "boolean":
                    return value.lower() in ("true", "yes", "y", "1")
                elif field_type == "number":
                    return float(value)
                else:
                    return value
                    
            except (EOFError, KeyboardInterrupt):
                return None
            except ValueError:
                print(f"Invalid {field_type} value. Please try again.")
    
    def _get_optional_field(self, field_name: str, field_info: Dict[str, Any]) -> Optional[Any]:
        """Get an optional field value from user."""
        description = field_info.get("description", field_name)
        default = field_info.get("default")
        field_type = field_info.get("type", "string")
        
        try:
            if default is not None:
                prompt = f"{description} (default: {default}): "
            else:
                prompt = f"{description} (optional): "
            
            value = input(prompt).strip()
            
            if not value:
                return default
            
            if field_type == "boolean":
                return value.lower() in ("true", "yes", "y", "1")
            elif field_type == "number":
                return float(value)
            else:
                return value
                
        except (EOFError, KeyboardInterrupt):
            return None
        except ValueError:
            return default
    
    def _display_preview(self, preview: Any) -> None:
        """Display task preview."""
        print("\n--- PREVIEW ---")
        
        if hasattr(preview, 'operations'):
            if preview.operations:
                for operation in preview.operations:
                    print(f"  {operation}")
            else:
                print("No operations to perform.")
            
            if hasattr(preview, 'estimated_changes'):
                print(f"\nEstimated changes: {preview.estimated_changes}")
        
        print("-" * 40)
    
    def _confirm_execution(self) -> bool:
        """Ask user to confirm task execution."""
        while True:
            try:
                response = input("Proceed with execution? (y/n): ").strip().lower()
                if response in ("y", "yes"):
                    return True
                elif response in ("n", "no"):
                    return False
                else:
                    print("Please enter 'y' for yes or 'n' for no.")
            except (EOFError, KeyboardInterrupt):
                return False
    
    def _display_task_result(self, result: TaskResult) -> None:
        """Display the results of task execution."""
        print("\n--- RESULTS ---")
        
        if result.success:
            print(f"✓ SUCCESS: {result.message}")
            print(f"Files processed: {result.files_processed}")
            print(f"Execution time: {result.execution_time:.2f} seconds")
        else:
            print(f"✗ FAILED: {result.message}")
            if result.errors:
                print("Errors:")
                for error in result.errors:
                    print(f"  - {error}")
        
        print("-" * 40)
    
    def run(self) -> None:
        """Run the main menu loop."""
        print("Welcome to Task Automation Script!")
        
        while True:
            self.display_main_menu()
            choice = self.get_user_choice()
            
            if not self.handle_task_selection(choice):
                break