"""
Field attribute system for Django Type Wrapper.

Provides the F() function and field attribute classes for configuring
Django fields using a concise syntax.
"""

from typing import Any, List
from django.db import models

from .exceptions import InvalidFieldAttributeError


class FieldDescriptor:
    """Descriptor that holds field attributes and applies them to Django fields"""
    
    def __init__(self, attributes: tuple):
        self.attributes = attributes
        self._validate_attribute_compatibility()
    
    def apply_to_field(self, field_class: type, **kwargs) -> models.Field:
        """Apply attributes to Django field instance"""
        # Validate each attribute against the field type
        for attr in self.attributes:
            if hasattr(attr, 'validate_field_type'):
                attr.validate_field_type(field_class)
        
        # Apply each attribute to the field kwargs
        for attr in self.attributes:
            if hasattr(attr, 'apply'):
                attr.apply(kwargs)
        
        return field_class(**kwargs)
    
    def _validate_attribute_compatibility(self):
        """Validate that field attributes are compatible (Requirement 6.2)"""
        # Let each attribute validate itself against the others
        for attr in self.attributes:
            if hasattr(attr, 'validate_compatibility'):
                attr.validate_compatibility(self.attributes)


def F(*attributes) -> FieldDescriptor:
    """
    Field descriptor function (Requirement 2.2)
    
    Creates a FieldDescriptor with the given attributes that will be applied
    to the Django field during model generation.
    
    Args:
        *attributes: Variable number of field attributes (PK, INDEX, desc(), etc.)
    
    Returns:
        FieldDescriptor: Descriptor containing the attributes
    """
    return FieldDescriptor(attributes)


# Base class for field attributes
class FieldAttribute:
    """Base class for field attributes"""
    
    def apply(self, field_kwargs: dict):
        """Apply this attribute to Django field kwargs"""
        raise NotImplementedError("Subclasses must implement apply method")
    
    def validate_compatibility(self, other_attributes: list, field_class: type = None):
        """
        Validate compatibility with other attributes and field type.
        
        Args:
            other_attributes: List of other attributes in the same field
            field_class: Django field class (if known)
        
        Raises:
            InvalidFieldAttributeError: When incompatible attributes are found
        """
        pass  # Default implementation does nothing
    
    def validate_field_type(self, field_class: type):
        """
        Validate that this attribute is compatible with the field type.
        
        Args:
            field_class: Django field class
            
        Raises:
            InvalidFieldAttributeError: When attribute is not compatible with field type
        """
        pass  # Default implementation allows all field types


class UniqueFieldAttribute(FieldAttribute):
    """Base class for field attributes that should only appear once per field"""
    
    def validate_compatibility(self, other_attributes: list, field_class: type = None):
        """Validate that only one instance of this attribute type is specified"""
        # Count instances of this attribute type
        same_type_count = sum(1 for attr in other_attributes if type(attr) == type(self))
        if same_type_count > 1:
            conflicting_attrs = [attr for attr in other_attributes if type(attr) == type(self)]
            raise InvalidFieldAttributeError(
                f"Multiple {type(self).__name__} attributes specified",
                conflicting_attributes=conflicting_attrs
            )
        
        # Call parent validation for additional checks
        super().validate_compatibility(other_attributes, field_class)


class __PK(UniqueFieldAttribute):
    """Primary key attribute (Requirement 2.3)"""
    
    def apply(self, field_kwargs: dict):
        field_kwargs['primary_key'] = True
    
    def validate_compatibility(self, other_attributes: list, field_class: type = None):
        """Validate PK compatibility"""
        # Call parent validation for duplication check
        super().validate_compatibility(other_attributes, field_class)
    
    def __str__(self):
        return "PK"


class __INDEX(UniqueFieldAttribute):
    """Database index attribute (Requirement 2.6)"""
    
    def apply(self, field_kwargs: dict):
        field_kwargs['db_index'] = True
    
    def __str__(self):
        return "INDEX"


PK = __PK()
INDEX = __INDEX()


class DESC(UniqueFieldAttribute):
    """Field description attribute (Requirement 2.4)"""
    
    def __init__(self, text: str):
        self.text = text
    
    def apply(self, field_kwargs: dict):
        field_kwargs['help_text'] = self.text
    
    def __str__(self):
        return f"DESC('{self.text}')"


# Relationship-specific attributes (Requirement 4.4)
class ON_DELETE(UniqueFieldAttribute):
    """Foreign key deletion behavior"""
    
    def __init__(self, delete_action):
        self.delete_action = delete_action
    
    def apply(self, field_kwargs: dict):
        field_kwargs['on_delete'] = self.delete_action
    
    def validate_field_type(self, field_class: type):
        """Validate that ON_DELETE is only used with ForeignKey fields"""
        if not issubclass(field_class, models.ForeignKey):
            raise InvalidFieldAttributeError(
                "ON_DELETE attribute can only be used with ForeignKey fields",
                conflicting_attributes=[self]
            )
    
    def __str__(self):
        return f"ON_DELETE({self.delete_action})"


class RELATED_NAME(UniqueFieldAttribute):
    """Related field name for reverse lookups"""
    
    def __init__(self, name: str):
        self.name = name
    
    def apply(self, field_kwargs: dict):
        field_kwargs['related_name'] = self.name
    
    def validate_field_type(self, field_class: type):
        """Validate that RELATED_NAME is only used with relationship fields"""
        if not issubclass(field_class, (models.ForeignKey, models.ManyToManyField)):
            raise InvalidFieldAttributeError(
                "RELATED_NAME attribute can only be used with ForeignKey or ManyToManyField",
                conflicting_attributes=[self]
            )
    
    def __str__(self):
        return f"RELATED_NAME('{self.name}')"


# Validator support (Requirement 2.5)
class VALIDATOR(FieldAttribute):
    """Custom validator attribute"""
    
    def __init__(self, validator_func):
        self.validator_func = validator_func
    
    def apply(self, field_kwargs: dict):
        if 'validators' not in field_kwargs:
            field_kwargs['validators'] = []
        field_kwargs['validators'].append(self.validator_func)
    
    def validate_compatibility(self, other_attributes: list, field_class: type = None):
        """Validate that validators are unique (no duplicate validator functions)"""
        validator_funcs = [attr.validator_func for attr in other_attributes if isinstance(attr, VALIDATOR)]
        if len(validator_funcs) != len(set(validator_funcs)):
            raise InvalidFieldAttributeError(
                "Duplicate validator functions specified",
                conflicting_attributes=[attr for attr in other_attributes if isinstance(attr, VALIDATOR)]
            )
    
    def __str__(self):
        return f"VALIDATOR({self.validator_func.__name__})"


# Additional common field attributes
class MAX_LENGTH(UniqueFieldAttribute):
    """Maximum length attribute for CharField"""
    
    def __init__(self, length: int):
        self.length = length
    
    def apply(self, field_kwargs: dict):
        field_kwargs['max_length'] = self.length
    
    def validate_field_type(self, field_class: type):
        """Validate that MAX_LENGTH is used with appropriate field types"""
        valid_field_types = (models.CharField, models.TextField, models.SlugField, models.EmailField, models.URLField)
        if not issubclass(field_class, valid_field_types):
            raise InvalidFieldAttributeError(
                f"MAX_LENGTH attribute can only be used with text-based fields, not {field_class.__name__}",
                conflicting_attributes=[self]
            )
    
    def __str__(self):
        return f"MAX_LENGTH({self.length})"


class DEFAULT(UniqueFieldAttribute):
    """Default value attribute"""
    
    def __init__(self, value):
        self.value = value
    
    def apply(self, field_kwargs: dict):
        field_kwargs['default'] = self.value
    
    def __str__(self):
        return f"DEFAULT({self.value})"


class UNIQUE(FieldAttribute):
    """
    Unique constraint attribute.
    
    - Without group_name: Sets unique=True on the field
    - With group_name: Creates unique_together constraint for fields with the same group_name
    """
    
    def __init__(self, group_name: str = None):
        self.group_name = group_name
    
    def apply(self, field_kwargs: dict):
        # Only set unique=True if no group_name is specified
        if self.group_name is None:
            field_kwargs['unique'] = True
        # If group_name is specified, unique_together will be handled at the model level
    
    def validate_compatibility(self, other_attributes: list, field_class: type = None):
        """Validate UNIQUE attribute compatibility"""
        # Count UNIQUE attributes without group_name (individual unique constraints)
        individual_unique_count = sum(
            1 for attr in other_attributes 
            if isinstance(attr, UNIQUE) and attr.group_name is None
        )
        
        if individual_unique_count > 1:
            conflicting_attrs = [
                attr for attr in other_attributes 
                if isinstance(attr, UNIQUE) and attr.group_name is None
            ]
            raise InvalidFieldAttributeError(
                "Multiple individual UNIQUE attributes specified",
                conflicting_attributes=conflicting_attrs
            )
        
        # Check for conflicts between individual unique and group unique
        group_unique_attrs = [
            attr for attr in other_attributes 
            if isinstance(attr, UNIQUE) and attr.group_name is not None
        ]
        
        if individual_unique_count > 0 and group_unique_attrs:
            raise InvalidFieldAttributeError(
                "Cannot combine individual UNIQUE with group UNIQUE constraints",
                conflicting_attributes=[attr for attr in other_attributes if isinstance(attr, UNIQUE)]
            )
        
        # Validate that only one group_name is specified per field
        group_names = [attr.group_name for attr in group_unique_attrs]
        if len(set(group_names)) > 1:
            raise InvalidFieldAttributeError(
                "Multiple different group names specified for UNIQUE constraints",
                conflicting_attributes=group_unique_attrs
            )
    
    def __str__(self):
        if self.group_name:
            return f"UNIQUE(group_name='{self.group_name}')"
        else:
            return "UNIQUE()"