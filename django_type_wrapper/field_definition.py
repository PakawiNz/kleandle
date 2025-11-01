"""
Field definition system for Django Type Wrapper.

Handles the creation and management of field definitions that combine
type hints with field attributes to generate Django fields.
"""

from typing import Type, Optional
from django.db import models

from .type_parser import parse_type_hint
from .fields import FieldDescriptor
from .exceptions import UnsupportedTypeError


class FieldDefinition:
    """
    Represents a field definition combining type hint and field attributes.
    
    This class stores all information needed to create a Django field,
    including the Python type, field attributes, and relationship information.
    """
    
    def __init__(self, name: str, python_type: Type, field_descriptor: Optional[FieldDescriptor] = None):
        """
        Initialize field definition.
        
        Args:
            name: Field name
            python_type: Python type hint for the field
            field_descriptor: Optional FieldDescriptor with attributes
        """
        self.name = name
        self.python_type = python_type
        self.field_descriptor = field_descriptor
        
        # Parse type hint to determine Django field properties
        try:
            self.django_field_class, self.is_optional, self.related_model = parse_type_hint(
                python_type, name
            )
            self.is_relationship = self.related_model is not None
        except UnsupportedTypeError as e:
            # Add field context to the error
            raise UnsupportedTypeError(
                str(e),
                field_name=name,
                wrapper_class=e.wrapper_class
            ) from e
    
    def create_django_field(self) -> models.Field:
        """
        Create Django field instance with applied attributes.
        
        Returns:
            models.Field: Configured Django field instance
        """
        field_kwargs = {}
        
        # Apply null/blank for optional fields (Requirement 1.3)
        if self.is_optional:
            field_kwargs['null'] = True
            field_kwargs['blank'] = True
        
        # Apply relationship-specific settings (Requirement 4.2, 4.3)
        if self.is_relationship and self.related_model:
            # Handle string references (ForwardRef)
            if isinstance(self.related_model, str):
                field_kwargs['to'] = self.related_model
            # If the related model is a wrapper class, use its Django model
            elif hasattr(self.related_model, 'get_django_model'):
                try:
                    field_kwargs['to'] = self.related_model.get_django_model()
                except:
                    # If Django model is not available yet, use string reference
                    if hasattr(self.related_model, '_table_name') and self.related_model._table_name:
                        field_kwargs['to'] = self.related_model._table_name.split('.')[1]
                    else:
                        field_kwargs['to'] = self.related_model.__name__
            else:
                field_kwargs['to'] = self.related_model
            
            # Set default on_delete behavior for ForeignKey fields
            if self.django_field_class == models.ForeignKey:
                # Check if ON_DELETE is already specified
                has_on_delete = False
                if self.field_descriptor:
                    from .fields import ON_DELETE
                    has_on_delete = any(isinstance(attr, ON_DELETE) for attr in self.field_descriptor.attributes)
                
                if not has_on_delete:
                    # Set default on_delete: CASCADE for required fields, SET_NULL for optional
                    if self.is_optional:
                        field_kwargs['on_delete'] = models.SET_NULL
                    else:
                        field_kwargs['on_delete'] = models.CASCADE
        
        # Apply default CharField max_length if not specified
        if self.django_field_class == models.CharField:
            # Check if max_length is already specified in field descriptor
            has_max_length = False
            if self.field_descriptor:
                from .fields import MAX_LENGTH
                has_max_length = any(isinstance(attr, MAX_LENGTH) for attr in self.field_descriptor.attributes)
            
            if not has_max_length:
                field_kwargs['max_length'] = 255  # Default max_length for CharField
        
        # Apply field descriptor attributes if present (Requirement 2.1, 2.2)
        if self.field_descriptor:
            return self.field_descriptor.apply_to_field(self.django_field_class, **field_kwargs)
        else:
            return self.django_field_class(**field_kwargs)
    
    def __repr__(self):
        """String representation for debugging"""
        return (f"FieldDefinition(name='{self.name}', "
                f"python_type={self.python_type}, "
                f"django_field={self.django_field_class.__name__}, "
                f"optional={self.is_optional}, "
                f"relationship={self.is_relationship})")