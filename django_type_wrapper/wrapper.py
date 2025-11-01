"""
Main Django Type Wrapper class.

Provides the base wrapper class that serves as both a model definition
template and a serializer for data conversion.
"""

import json
from typing import Dict, Any, Type, Optional
from django.db import models

from .metaclass import WrapperMeta
from .serializers import TypeSerializerRegistry
from .exceptions import ModelGenerationError


class DjangoTypeWrapper(metaclass=WrapperMeta):
    """
    Base wrapper class that serves as both model definition and serializer.
    
    Uses metaclass to automatically process type hints and generate Django models
    when table parameter is provided during class creation.
    """
    
    # Class attributes set by metaclass
    _field_definitions: Dict[str, Any] = {}
    _django_model: Optional[Type[models.Model]] = None
    _table_name: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Serialize instance to dictionary (Requirement 3.1).
        
        Converts the wrapper instance to a dictionary representation,
        handling nested relationships and type conversions.
        
        Returns:
            Dict[str, Any]: Dictionary representation of the instance
        """
        result = {}
        
        for field_name, field_def in self._field_definitions.items():
            value = getattr(self, field_name, None)
            
            if value is not None:
                # Handle nested serialization for relationships (Requirement 4.5)
                if field_def.is_relationship and hasattr(value, 'to_dict'):
                    if isinstance(value, list):  # Many-to-many
                        result[field_name] = [
                            item.to_dict() if hasattr(item, 'to_dict') else str(item) 
                            for item in value
                        ]
                    else:  # Foreign key
                        result[field_name] = value.to_dict()
                else:
                    # Handle type conversion during serialization (Requirement 3.5)
                    result[field_name] = self._serialize_field_value(value, field_def)
            elif field_def.is_optional:
                result[field_name] = None
        
        return result
    
    def to_json(self) -> str:
        """
        Serialize instance to JSON string (Requirement 3.1).
        
        Returns:
            str: JSON string representation of the instance
        """
        return json.dumps(self.to_dict(), default=str)
    
    def _serialize_field_value(self, value: Any, field_def: Any) -> Any:
        """
        Handle field type conversion during serialization.
        
        Args:
            value: The field value to serialize
            field_def: Field definition containing type information
        
        Returns:
            Any: Serialized value
        """
        if value is None:
            return None
        
        # Use type-specific serializer
        serializer = TypeSerializerRegistry.get_serializer(field_def.python_type)
        return serializer.serialize(value)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DjangoTypeWrapper':
        """
        Create instance from dictionary (Requirement 3.2).
        
        Args:
            data: Dictionary containing field values
        
        Returns:
            DjangoTypeWrapper: New instance with values from dictionary
        """
        instance = cls()
        
        for field_name, value in data.items():
            if field_name in cls._field_definitions:
                field_def = cls._field_definitions[field_name]
                # Handle type conversion during deserialization (Requirement 3.5)
                converted_value = cls._deserialize_field_value(value, field_def)
                setattr(instance, field_name, converted_value)
        
        # Respect field validation rules (Requirement 3.3)
        cls._validate_instance(instance)
        return instance
    
    @classmethod
    def from_json(cls, json_str: str) -> 'DjangoTypeWrapper':
        """
        Create instance from JSON string (Requirement 3.2).
        
        Args:
            json_str: JSON string containing field values
        
        Returns:
            DjangoTypeWrapper: New instance with values from JSON
        """
        data = json.loads(json_str)
        return cls.from_dict(data)
    
    @classmethod
    def _deserialize_field_value(cls, value: Any, field_def: Any) -> Any:
        """
        Handle field type conversion during deserialization.
        
        Args:
            value: The serialized value to convert
            field_def: Field definition containing type information
        
        Returns:
            Any: Deserialized value in proper Python type
        """
        if value is None and field_def.is_optional:
            return None
        
        # Use type-specific deserializer
        deserializer = TypeSerializerRegistry.get_deserializer(field_def.python_type)
        return deserializer.deserialize(value, field_def.python_type)
    
    @classmethod
    def _validate_instance(cls, instance: 'DjangoTypeWrapper') -> None:
        """
        Validate instance against field definitions (Requirement 3.3).
        
        Args:
            instance: Instance to validate
            
        Raises:
            ValueError: When validation fails
        """
        for field_name, field_def in cls._field_definitions.items():
            value = getattr(instance, field_name, None)
            
            # Check required fields (skip fields with default values or primary keys)
            if value is None and not field_def.is_optional:
                # Check if field has a default value or is a primary key
                has_default = False
                is_primary_key = False
                if field_def.field_descriptor:
                    from .fields import DEFAULT, PK
                    has_default = any(isinstance(attr, DEFAULT) for attr in field_def.field_descriptor.attributes)
                    is_primary_key = any(attr is PK for attr in field_def.field_descriptor.attributes)
                
                if not has_default and not is_primary_key:
                    raise ValueError(f"Required field '{field_name}' cannot be None")
            
            # Apply Django field validators if available
            if field_def.field_descriptor and hasattr(field_def.field_descriptor, 'attributes'):
                from .fields import VALIDATOR
                for attr in field_def.field_descriptor.attributes:
                    if isinstance(attr, VALIDATOR):
                        try:
                            attr.validator_func(value)
                        except Exception as e:
                            raise ValueError(f"Validation failed for field '{field_name}': {str(e)}")
    
    @classmethod
    def get_django_model(cls) -> Type[models.Model]:
        """
        Get the associated Django model (Requirement 3.4).
        
        Returns:
            Type[models.Model]: The generated Django model class
            
        Raises:
            ModelGenerationError: When no Django model has been generated
        """
        if cls._django_model is None:
            raise ModelGenerationError(
                "No Django model generated. Ensure class is defined with table parameter.",
                wrapper_class=cls.__name__
            )
        return cls._django_model
    
    @classmethod
    def get_table_name(cls) -> Optional[str]:
        """
        Get the table name used for Django model generation.
        
        Returns:
            Optional[str]: Table name or None if no model generated
        """
        return cls._table_name
    
    @classmethod
    def has_django_model(cls) -> bool:
        """
        Check if this wrapper class has a generated Django model.
        
        Returns:
            bool: True if Django model exists, False otherwise
        """
        return cls._django_model is not None
    
    @classmethod
    def get_field_names(cls) -> list:
        """
        Get list of field names defined in this wrapper class.
        
        Returns:
            list: List of field names
        """
        return list(cls._field_definitions.keys())
    
    @classmethod
    def get_field_definition(cls, field_name: str):
        """
        Get field definition for a specific field.
        
        Args:
            field_name: Name of the field
        
        Returns:
            FieldDefinition: Field definition or None if not found
        """
        return cls._field_definitions.get(field_name)
    
    def __init__(self, **kwargs):
        """
        Initialize wrapper instance.
        
        Args:
            **kwargs: Field values to set on the instance
        """
        # Set field values from kwargs
        for field_name, value in kwargs.items():
            if field_name in self._field_definitions:
                setattr(self, field_name, value)
    
    def __repr__(self):
        """String representation for debugging"""
        class_name = self.__class__.__name__
        field_values = []
        
        for field_name in self._field_definitions:
            value = getattr(self, field_name, None)
            if value is not None:
                field_values.append(f"{field_name}={repr(value)}")
        
        fields_str = ", ".join(field_values)
        return f"{class_name}({fields_str})"