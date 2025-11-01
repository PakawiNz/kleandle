# Contributing to Django Type Wrapper

Thank you for your interest in contributing to Django Type Wrapper! This document provides guidelines and information for contributors.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Contributing Guidelines](#contributing-guidelines)
- [Testing](#testing)
- [Documentation](#documentation)
- [Pull Request Process](#pull-request-process)
- [Issue Reporting](#issue-reporting)

## Code of Conduct

This project adheres to a code of conduct that we expect all contributors to follow. Please be respectful and constructive in all interactions.

## Getting Started

### Prerequisites

- Python 3.8 or higher
- Django 3.2 or higher
- Git

### Development Setup

1. **Fork and Clone the Repository**

```bash
git clone https://github.com/yourusername/django-type-wrapper.git
cd django-type-wrapper
```

2. **Create a Virtual Environment**

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. **Install Dependencies**

```bash
pip install -e .
pip install -r requirements-dev.txt
```

4. **Run Tests to Verify Setup**

```bash
python -m pytest
```

## Contributing Guidelines

### Types of Contributions

We welcome several types of contributions:

- **Bug Fixes**: Fix issues in the codebase
- **Feature Enhancements**: Add new functionality
- **Documentation**: Improve or add documentation
- **Tests**: Add or improve test coverage
- **Performance**: Optimize existing code
- **Examples**: Add usage examples

### Coding Standards

#### Python Style

- Follow PEP 8 style guidelines
- Use type hints for all function parameters and return values
- Maximum line length: 100 characters
- Use meaningful variable and function names

#### Code Organization

- Keep functions and methods focused and small
- Use docstrings for all public functions, classes, and methods
- Follow the existing project structure

#### Example Code Style

```python
from typing import Optional, Type, Dict, Any
from django.db import models

def parse_type_hint(
    type_hint: Type, 
    field_name: str, 
    wrapper_class_name: Optional[str] = None
) -> tuple[Type[models.Field], bool, Optional[Type]]:
    """
    Parse type hint and determine Django field type.
    
    Args:
        type_hint: The Python type hint to parse
        field_name: Name of the field being parsed
        wrapper_class_name: Name of the wrapper class (for error context)
    
    Returns:
        tuple: (django_field_class, is_optional, related_model)
    
    Raises:
        UnsupportedTypeError: When type hint cannot be mapped to Django field
    """
    # Implementation here
    pass
```

### Commit Guidelines

#### Commit Message Format

Use the following format for commit messages:

```
<type>(<scope>): <subject>

<body>

<footer>
```

#### Types

- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

#### Examples

```
feat(fields): add UNIQUE group constraint support

Add support for UNIQUE field attribute with group names to create
unique_together constraints on Django models.

Closes #123
```

```
fix(serialization): handle None values in nested relationships

Fix issue where None values in relationship fields caused
serialization to fail.

Fixes #456
```

### Branch Naming

Use descriptive branch names:

- `feature/unique-group-constraints`
- `fix/serialization-none-values`
- `docs/api-reference-update`
- `test/field-validation-coverage`

## Testing

### Running Tests

```bash
# Run all tests
python -m pytest

# Run specific test file
python -m pytest test_type_parser.py

# Run with coverage
python -m pytest --cov=django_type_wrapper

# Run specific test class
python -m pytest test_type_parser.py::TestBasicTypeMappings
```

### Test Structure

Tests are organized by component:

- `test_type_parser.py` - Type hint parsing tests
- `test_field_attributes.py` - Field attribute system tests
- `test_serializers.py` - Serialization system tests
- `test_metaclass.py` - Metaclass functionality tests
- `test_wrapper_class.py` - Main wrapper class tests
- `test_model_generation.py` - Django model generation tests
- `test_error_handling.py` - Error handling and edge cases
- `test_integration.py` - Integration tests
- `test_unique_groups.py` - UNIQUE constraint functionality

### Writing Tests

#### Test Guidelines

1. **Test Naming**: Use descriptive test names that explain what is being tested
2. **Test Structure**: Follow Arrange-Act-Assert pattern
3. **Test Coverage**: Aim for high test coverage, especially for new features
4. **Edge Cases**: Include tests for edge cases and error conditions
5. **Documentation**: Add docstrings to test classes and complex test methods

#### Example Test

```python
class TestFieldAttributeValidation(unittest.TestCase):
    """Test field attribute validation logic"""
    
    def test_multiple_pk_attributes_raises_error(self):
        """Test that multiple PK attributes raise InvalidFieldAttributeError"""
        with self.assertRaises(InvalidFieldAttributeError) as context:
            F(PK, PK)
        
        error = context.exception
        self.assertIn("Multiple __PK attributes specified", str(error))
        self.assertEqual(len(error.conflicting_attributes), 2)
    
    def test_multiple_desc_attributes_raises_error(self):
        """Test that multiple DESC attributes raise InvalidFieldAttributeError"""
        with self.assertRaises(InvalidFieldAttributeError) as context:
            F(DESC("First"), DESC("Second"))
        
        error = context.exception
        self.assertIn("Multiple DESC attributes specified", str(error))
```

### Test Requirements

- All new features must include comprehensive tests
- Bug fixes must include regression tests
- Tests should cover both success and failure cases
- Integration tests should verify end-to-end functionality

## Documentation

### Types of Documentation

1. **API Documentation**: Docstrings in code
2. **User Guide**: README.md and usage examples
3. **Developer Documentation**: This file and technical docs
4. **Examples**: Working code examples

### Documentation Standards

#### Docstrings

Use Google-style docstrings:

```python
def create_django_field(self) -> models.Field:
    """
    Create Django field instance with applied attributes.
    
    This method applies all field attributes from the field descriptor
    to create a properly configured Django field instance.
    
    Returns:
        models.Field: Configured Django field instance
        
    Raises:
        InvalidFieldAttributeError: When field attributes are incompatible
        
    Example:
        >>> field_def = FieldDefinition("name", str, F(MAX_LENGTH(50)))
        >>> django_field = field_def.create_django_field()
        >>> isinstance(django_field, models.CharField)
        True
    """
```

#### README Updates

When adding new features:

1. Update the feature list
2. Add usage examples
3. Update API reference if needed
4. Add troubleshooting information if applicable

### Building Documentation

```bash
# Generate API documentation
python -m pydoc django_type_wrapper

# Validate README links
python scripts/validate_readme.py
```

## Pull Request Process

### Before Submitting

1. **Run Tests**: Ensure all tests pass
2. **Check Style**: Run linting tools
3. **Update Documentation**: Update relevant documentation
4. **Add Tests**: Include tests for new functionality
5. **Check Coverage**: Ensure test coverage is maintained

### Pull Request Checklist

- [ ] Tests pass locally
- [ ] Code follows project style guidelines
- [ ] Documentation is updated
- [ ] Commit messages follow guidelines
- [ ] Branch is up to date with main
- [ ] No merge conflicts

### Pull Request Template

```markdown
## Description

Brief description of changes made.

## Type of Change

- [ ] Bug fix (non-breaking change which fixes an issue)
- [ ] New feature (non-breaking change which adds functionality)
- [ ] Breaking change (fix or feature that would cause existing functionality to not work as expected)
- [ ] Documentation update

## Testing

- [ ] Added tests for new functionality
- [ ] All tests pass
- [ ] Test coverage maintained or improved

## Checklist

- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] No breaking changes (or breaking changes documented)

## Related Issues

Closes #issue_number
```

### Review Process

1. **Automated Checks**: CI/CD pipeline runs tests and checks
2. **Code Review**: Maintainers review code for quality and correctness
3. **Feedback**: Address any feedback from reviewers
4. **Approval**: Once approved, PR will be merged

## Issue Reporting

### Bug Reports

Use the bug report template:

```markdown
## Bug Description

A clear description of the bug.

## Steps to Reproduce

1. Step one
2. Step two
3. Step three

## Expected Behavior

What you expected to happen.

## Actual Behavior

What actually happened.

## Environment

- Python version:
- Django version:
- Django Type Wrapper version:
- Operating System:

## Additional Context

Any additional information that might be helpful.
```

### Feature Requests

Use the feature request template:

```markdown
## Feature Description

A clear description of the feature you'd like to see.

## Use Case

Describe the use case and why this feature would be valuable.

## Proposed Solution

If you have ideas for how this could be implemented.

## Alternatives Considered

Any alternative solutions you've considered.

## Additional Context

Any additional context or screenshots.
```

### Issue Labels

- `bug` - Something isn't working
- `enhancement` - New feature or request
- `documentation` - Improvements or additions to documentation
- `good first issue` - Good for newcomers
- `help wanted` - Extra attention is needed
- `question` - Further information is requested

## Development Workflow

### Setting Up Development Environment

1. **Install Development Dependencies**

```bash
pip install -r requirements-dev.txt
```

2. **Install Pre-commit Hooks**

```bash
pre-commit install
```

3. **Run Quality Checks**

```bash
# Linting
flake8 django_type_wrapper/

# Type checking
mypy django_type_wrapper/

# Security checks
bandit -r django_type_wrapper/
```

### Making Changes

1. **Create Feature Branch**

```bash
git checkout -b feature/your-feature-name
```

2. **Make Changes**

- Write code following style guidelines
- Add tests for new functionality
- Update documentation as needed

3. **Test Changes**

```bash
# Run tests
python -m pytest

# Check coverage
python -m pytest --cov=django_type_wrapper --cov-report=html
```

4. **Commit Changes**

```bash
git add .
git commit -m "feat(component): add new feature"
```

5. **Push and Create PR**

```bash
git push origin feature/your-feature-name
```

### Code Quality Tools

#### Linting

```bash
# Check code style
flake8 django_type_wrapper/

# Auto-format code
black django_type_wrapper/

# Sort imports
isort django_type_wrapper/
```

#### Type Checking

```bash
# Run type checker
mypy django_type_wrapper/
```

#### Security

```bash
# Security linting
bandit -r django_type_wrapper/
```

## Release Process

### Version Numbering

We follow [Semantic Versioning](https://semver.org/):

- `MAJOR.MINOR.PATCH`
- Major: Breaking changes
- Minor: New features (backward compatible)
- Patch: Bug fixes (backward compatible)

### Release Checklist

1. Update version number
2. Update CHANGELOG.md
3. Run full test suite
4. Create release tag
5. Build and publish package
6. Update documentation

## Getting Help

### Communication Channels

- **GitHub Issues**: For bug reports and feature requests
- **GitHub Discussions**: For questions and general discussion
- **Email**: For security issues (security@django-type-wrapper.org)

### Resources

- [Django Documentation](https://docs.djangoproject.com/)
- [Python Type Hints](https://docs.python.org/3/library/typing.html)
- [Testing Best Practices](https://docs.python.org/3/library/unittest.html)

## Recognition

Contributors will be recognized in:

- CONTRIBUTORS.md file
- Release notes
- GitHub contributors page

Thank you for contributing to Django Type Wrapper!