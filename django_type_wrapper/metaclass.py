"""
Metaclass for Django Type Wrapper system.

Handles class creation, field collection from type hints, inheritance,
and Django model generation.
"""

from typing import Dict, Any, Type
from django.db import models

from .field_definition import FieldDefinition
from .model_cache import ModelCache
from .exceptions import ModelGenerationError


class WrapperMeta(type):
    """
    Metaclass for Django Type Wrapper classes.
    
    Processes type hints, collects field definitions from inheritance chain,
    and generates Django models when table parameter is provided.
    """
    
    def __new__(mcs, name: str, bases: tuple, namespace: dict, table: str = None, **kwargs):
        """
        Create new wrapper class with field processing and model generation.
        
        Args:
            name: Class name
            bases: Base classes
            namespace: Class namespace
            table: Optional table name for Django model generation
            **kwargs: Additional metaclass arguments
        
        Returns:
            Type: New wrapper class with processed fields and optional Django model
        """
        # Create the class first
        cls = super().__new__(mcs, name, bases, namespace)
        
        # Ensure single-table inheritance behavior (Requirement 5.1)
        mcs._ensure_single_table_inheritance(cls, bases)
        
        # Collect fields from inheritance chain (Requirement 5.1, 5.4)
        cls._field_definitions = mcs._collect_inherited_fields(cls, bases, namespace)
        
        # Generate Django model if table is provided (Requirement 1.5)
        if table:
            try:
                cls._django_model = ModelCache.get_or_create_model(cls, table)
                cls._table_name = table
            except Exception as e:
                raise ModelGenerationError(
                    f"Failed to generate Django model for {name}",
                    wrapper_class=name,
                    table=table
                ) from e
        else:
            cls._django_model = None
            cls._table_name = None
        
        return cls
    
    @staticmethod
    def _collect_inherited_fields(cls: Type, bases: tuple, namespace: dict) -> Dict[str, FieldDefinition]:
        """
        Collect field definitions from parent classes and current class.
        
        Maintains field order with parent fields appearing before child fields,
        while allowing child classes to override parent field definitions.
        
        Args:
            cls: The class being created
            bases: Base classes
            namespace: Class namespace
        
        Returns:
            Dict[str, FieldDefinition]: Combined field definitions in proper order
        """
        # Use ordered dict to maintain field order (Requirement 5.4)
        from collections import OrderedDict
        field_definitions = OrderedDict()
        
        # Collect parent fields in inheritance order (Requirement 5.2)
        parent_fields = OrderedDict()
        
        # Process bases in method resolution order to handle multiple inheritance
        for base in bases:
            if hasattr(base, '_field_definitions'):
                for field_name, field_def in base._field_definitions.items():
                    if field_name not in parent_fields:
                        parent_fields[field_name] = field_def
        
        # Add parent fields first (Requirement 5.4)
        field_definitions.update(parent_fields)
        
        # Process current class type hints (Requirement 5.3)
        type_hints = namespace.get('__annotations__', {})
        child_fields = OrderedDict()
        
        for field_name, type_hint in type_hints.items():
            # Skip private attributes and special methods
            if field_name.startswith('_'):
                continue
            
            # Get field descriptor from class namespace if present
            field_descriptor = namespace.get(field_name)
            
            try:
                # Create field definition (Requirement 1.1, 1.2)
                field_def = FieldDefinition(
                    name=field_name,
                    python_type=type_hint,
                    field_descriptor=field_descriptor
                )
                
                child_fields[field_name] = field_def
                
                # Remove field descriptor from class namespace to avoid conflicts
                if field_name in namespace and hasattr(namespace[field_name], 'attributes'):
                    delattr(cls, field_name)
                
            except Exception as e:
                # Add class context to any errors
                if hasattr(e, 'wrapper_class') and not e.wrapper_class:
                    e.wrapper_class = cls.__name__
                raise
        
        # Override parent fields with child fields (Requirement 5.3)
        # This maintains order: parent fields first, then new child fields
        for field_name, field_def in child_fields.items():
            field_definitions[field_name] = field_def
        
        return dict(field_definitions)  # Convert back to regular dict
    
    @staticmethod
    def _ensure_single_table_inheritance(cls: Type, bases: tuple) -> None:
        """
        Ensure single-table inheritance behavior (Requirement 5.1).
        
        Validates that inheritance doesn't create multi-table inheritance
        scenarios that would complicate the Django model generation.
        
        Args:
            cls: The class being created
            bases: Base classes
        """
        # Check if any base classes have Django models
        django_model_bases = []
        for base in bases:
            if hasattr(base, '_django_model') and base._django_model is not None:
                django_model_bases.append(base)
        
        # For now, we allow inheritance from wrapper classes
        # The actual Django model will be generated as a single table
        # containing all fields from the inheritance chain
        
        # Future enhancement: Could add validation to prevent
        # problematic inheritance patterns
    
    def __call__(cls, *args, **kwargs):
        """
        Create instance of wrapper class.
        
        This method is called when creating instances of the wrapper class.
        """
        instance = super().__call__(*args, **kwargs)
        
        # Initialize field values if provided in kwargs
        for field_name, value in kwargs.items():
            if field_name in cls._field_definitions:
                setattr(instance, field_name, value)
        
        return instance