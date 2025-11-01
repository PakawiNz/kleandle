"""
Django Type Wrapper - A metaclass-based system for defining Django models using type hints.

This package provides a wrapper class that serves as both a model definition template
and a serializer for data conversion. Django models are generated dynamically during
class creation when table information is provided via metaclass kwargs.
"""

from .wrapper import DjangoTypeWrapper
from .fields import (
    F, DESC, ON_DELETE, RELATED_NAME, PK, INDEX,
    MAX_LENGTH, DEFAULT, UNIQUE, VALIDATOR
)
from .exceptions import (
    UnsupportedTypeError,
    InvalidFieldAttributeError,
    ModelGenerationError,
    ModelReferenceError
)

__version__ = "1.0.0"
__all__ = [
    "DjangoTypeWrapper",
    "F",
    "DESC",
    "ON_DELETE", 
    "RELATED_NAME",
    "PK",
    "INDEX",
    "MAX_LENGTH",
    "DEFAULT",
    "UNIQUE",
    "VALIDATOR",
    "UnsupportedTypeError",
    "InvalidFieldAttributeError",
    "ModelGenerationError",
    "ModelReferenceError",
]