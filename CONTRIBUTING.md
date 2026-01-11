# Contributing to Task Automation Script

Thank you for your interest in contributing to the Task Automation Script! This document provides guidelines for contributing to the project.

## Getting Started

### Prerequisites
- Python 3.8 or higher
- Git
- Basic understanding of Python and command-line tools

### Development Setup
1. Fork the repository
2. Clone your fork:
   ```bash
   git clone https://github.com/yourusername/task-automation-script.git
   cd task-automation-script
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run tests to ensure everything works:
   ```bash
   python final_test.py
   ```

## Development Guidelines

### Code Style
- Follow PEP 8 Python style guidelines
- Use type hints where appropriate
- Write clear, descriptive docstrings
- Keep functions focused and modular

### Architecture
The project follows a modular architecture:
- `task_automation/core/`: Core interfaces and configuration
- `task_automation/modules/`: Task modules (file organizer, batch renamer, etc.)
- `task_automation/utils/`: Utility functions (filesystem, safety, logging)
- `task_automation/ui/`: User interface components

### Adding New Features

#### Adding a New Task Module
1. Create a new file in `task_automation/modules/`
2. Implement the `TaskModule` interface from `core/interfaces.py`
3. Add configuration schema and validation
4. Register the module in `app.py`
5. Add tests and documentation

#### Adding New File Categories
1. Update the categories in `core/config.py`
2. Add corresponding extensions
3. Update tests to cover new categories

### Testing
- Write tests for all new functionality
- Ensure existing tests continue to pass
- Test cross-platform compatibility
- Include both unit tests and integration tests

### Documentation
- Update README.md for user-facing changes
- Update CHANGELOG.md with new features
- Add docstrings to all public functions
- Update help text and examples

## Submitting Changes

### Pull Request Process
1. Create a feature branch from main:
   ```bash
   git checkout -b feature/your-feature-name
   ```
2. Make your changes and commit them:
   ```bash
   git commit -m "Add: brief description of changes"
   ```
3. Push to your fork:
   ```bash
   git push origin feature/your-feature-name
   ```
4. Create a pull request with:
   - Clear description of changes
   - Reference to any related issues
   - Screenshots or examples if applicable

### Commit Message Format
Use clear, descriptive commit messages:
- `Add: new feature or functionality`
- `Fix: bug fixes`
- `Update: improvements to existing features`
- `Docs: documentation changes`
- `Test: test-related changes`

## Code Review Process
- All changes require review before merging
- Address feedback promptly and professionally
- Ensure CI tests pass
- Maintain backward compatibility when possible

## Reporting Issues
- Use GitHub Issues for bug reports and feature requests
- Provide clear reproduction steps for bugs
- Include system information (OS, Python version)
- Search existing issues before creating new ones

## Feature Requests
- Describe the use case and benefit
- Provide examples of how the feature would work
- Consider implementation complexity
- Discuss with maintainers before starting large features

## Questions and Support
- Use GitHub Discussions for questions
- Check existing documentation first
- Be respectful and constructive in all interactions

## License
By contributing, you agree that your contributions will be licensed under the MIT License.

Thank you for contributing to make file automation easier for everyone!