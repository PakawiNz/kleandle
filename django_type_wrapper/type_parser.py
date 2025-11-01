"""
Type hint parsing system for Django Type Wrapper.

Maps Python type hints to Django field types and handles complex type scenarios
like Optional types, relationships, and many-to-many fields.
"""

import datetime
import decimal
import uuid
from typing import Union, List, Optional, Type, get_origin, get_args
from django.db import models

from .exceptions import UnsupportedTypeError


# Mapping of Python types to Django field classes
TYPE_MAPPING = {
    str: models.CharField,
    int: models.IntegerField,
    float: models.FloatField,
    bool: models.BooleanField,
    datetime.datetime: models.DateTimeField,
    datetime.date: models.DateField,
    datetime.time: models.TimeField,
    uuid.UUID: models.UUIDField,
    decimal.Decimal: models.DecimalField,
    dict: models.JSONField,
    bytes: models.BinaryField,
}


def is_optional(type_hint: Type) -> bool:
    """Check if a type hint represents an Optional type (Union[Type, None])"""
    origin = get_origin(type_hint)
    if origin is Union:
        args = get_args(type_hint)
        return len(args) == 2 and type(None) in args
    return False


def get_optional_inner_type(type_hint: Type) -> Type:
    """Extract the non-None type from Optional[Type]"""
    if is_optional(type_hint):
        args = get_args(type_hint)
        return next(arg for arg in args if arg is not type(None))
    return type_hint


def is_list_type(type_hint: Type) -> bool:
    """Check if a type hint represents a List type"""
    origin = get_origin(type_hint)
    return origin is list or origin is List


def get_list_inner_type(type_hint: Type) -> Type:
    """Extract the inner type from List[Type]"""
    if is_list_type(type_hint):
        args = get_args(type_hint)
        if args:
            return args[0]
    raise ValueError(f"Cannot extract inner type from {type_hint}")


def is_model_class(type_hint: Type) -> bool:
    """Check if a type hint represents a Django model class or wrapper class"""
    # Handle ForwardRef (string type hints)
    if hasattr(type_hint, '__forward_arg__'):
        # For now, assume forward references are model classes
        # This could be enhanced with more sophisticated resolution
        return True
    
    if not isinstance(type_hint, type):
        return False
    
    # Check if it's a Django model
    try:
        if issubclass(type_hint, models.Model):
            return True
    except TypeError:
        pass
    
    # Check if it's a wrapper class (has _field_definitions attribute)
    if hasattr(type_hint, '_field_definitions'):
        return True
    
    # Check if it uses the WrapperMeta metaclass
    from .metaclass import WrapperMeta
    try:
        if isinstance(type_hint, WrapperMeta):
            return True
    except TypeError:
        pass
    
    # Check if it's a subclass of DjangoTypeWrapper
    try:
        from .wrapper import DjangoTypeWrapper
        if issubclass(type_hint, DjangoTypeWrapper):
            return True
    except (TypeError, ImportError):
        pass
    
    return False


def parse_base_type(type_hint: Type) -> Optional[Type[models.Field]]:
    """Map basic Python types to Django fields"""
    return TYPE_MAPPING.get(type_hint)


def parse_type_hint(type_hint: Type, field_name: str, wrapper_class_name: str = None) -> tuple[Type[models.Field], bool, Optional[Type]]:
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
    try:
        # Handle Optional[Type] -> Union[Type, None] (Requirement 1.3)
        if is_optional(type_hint):
            inner_type = get_optional_inner_type(type_hint)
            django_field_class, _, related_model = parse_type_hint(inner_type, field_name, wrapper_class_name)
            return django_field_class, True, related_model
        
        # Handle List[ModelClass] for many-to-many (Requirement 4.3)
        if is_list_type(type_hint):
            try:
                inner_type = get_list_inner_type(type_hint)
            except ValueError as e:
                raise UnsupportedTypeError(
                    f"Invalid List type annotation: {str(e)}",
                    field_name=field_name,
                    wrapper_class=wrapper_class_name
                )
            
            if is_model_class(inner_type):
                # Handle ForwardRef by using string reference
                if hasattr(inner_type, '__forward_arg__'):
                    return models.ManyToManyField, False, inner_type.__forward_arg__
                return models.ManyToManyField, False, inner_type
            else:
                # Provide helpful suggestions for common mistakes
                suggestions = []
                if hasattr(inner_type, '__name__'):
                    suggestions.append(f"Ensure {inner_type.__name__} is a Django model or wrapper class")
                
                raise UnsupportedTypeError(
                    f"List type must contain model class, got {inner_type}. " +
                    ("Suggestions: " + "; ".join(suggestions) if suggestions else ""),
                    field_name=field_name,
                    wrapper_class=wrapper_class_name
                )
        
        # Handle direct model references for foreign keys (Requirement 4.2)
        if is_model_class(type_hint):
            # Handle ForwardRef by using string reference
            if hasattr(type_hint, '__forward_arg__'):
                return models.ForeignKey, False, type_hint.__forward_arg__
            return models.ForeignKey, False, type_hint
        
        # Handle basic types (Requirement 1.2, 1.4)
        django_field_class = parse_base_type(type_hint)
        if django_field_class is None:
            # Provide helpful error message with supported types
            supported_types = list(TYPE_MAPPING.keys())
            type_names = [t.__name__ for t in supported_types]
            
            raise UnsupportedTypeError(
                f"Unsupported type hint: {type_hint}. Supported types: {', '.join(type_names)}",
                field_name=field_name,
                wrapper_class=wrapper_class_name
            )
        
        return django_field_class, False, None
        
    except Exception as e:
        # Re-raise UnsupportedTypeError with context, wrap other exceptions
        if isinstance(e, UnsupportedTypeError):
            raise
        else:
            raise UnsupportedTypeError(
                f"Error parsing type hint {type_hint}: {str(e)}",
                field_name=field_name,
                wrapper_class=wrapper_class_name
            ) from e