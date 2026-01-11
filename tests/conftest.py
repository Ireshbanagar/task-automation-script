"""Pytest configuration and fixtures."""

import pytest
import tempfile
import shutil
from pathlib import Path
from task_automation.core.config import ConfigurationManager, AppConfig


@pytest.fixture
def temp_dir():
    """Create a temporary directory for testing."""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    shutil.rmtree(temp_path, ignore_errors=True)


@pytest.fixture
def sample_files(temp_dir):
    """Create sample files for testing."""
    files = []
    
    # Create various file types
    extensions = ['.txt', '.jpg', '.mp4', '.pdf', '.py', '.zip']
    for i, ext in enumerate(extensions):
        file_path = temp_dir / f"sample_{i}{ext}"
        file_path.write_text(f"Sample content for file {i}")
        files.append(file_path)
    
    return files


@pytest.fixture
def config_manager(temp_dir):
    """Create a configuration manager with temporary config file."""
    config_file = temp_dir / "test_config.json"
    return ConfigurationManager(config_file)


@pytest.fixture
def default_config():
    """Provide default application configuration."""
    return AppConfig()