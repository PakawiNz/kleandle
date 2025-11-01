"""
Model generation and caching system for Django Type Wrapper.

Handles the creation and caching of Django models from wrapper class definitions
to avoid regenerating the same model multiple times.
"""

import re
from typing import Dict, Tuple, Type
from django.db import models

from .exceptions import ModelGenerationError, ModelReferenceError


def validate_table_name(table: str, wrapper_class_name: str = None) -> Tuple[str, str]:
    """
    Validate table name format and return app and model names.
    
    Args:
        table: Table name in format 'app.ModelName'
        wrapper_class_name: Name of wrapper class for error context
    
    Returns:
        Tuple[str, str]: (app_name, model_name)
        
    Raises:
        ModelGenerationError: When table name format is invalid
    """
    if not isinstance(table, str) or not table:
        raise ModelGenerationError(
            "table must be a non-empty string",
            wrapper_class=wrapper_class_name,
            table=table
        )
    
    if '.' not in table:
        raise ModelGenerationError(
            f"Invalid table format: {table}. Expected 'app.ModelName'",
            wrapper_class=wrapper_class_name,
            table=table
        )
    
    parts = table.split('.')
    if len(parts) != 2:
        raise ModelGenerationError(
            f"Invalid table format: {table}. Expected exactly one dot separating app and model name",
            wrapper_class=wrapper_class_name,
            table=table
        )
    
    app_name, model_name = parts
    
    # Validate app name
    if not app_name or not app_name.strip():
        raise ModelGenerationError(
            f"App name cannot be empty in table: {table}",
            wrapper_class=wrapper_class_name,
            table=table
        )
    
    # Validate model name
    if not model_name or not model_name.strip():
        raise ModelGenerationError(
            f"Model name cannot be empty in table: {table}",
            wrapper_class=wrapper_class_name,
            table=table
        )
    
    # Validate app name format (should be valid Python identifier)
    if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', app_name):
        raise ModelGenerationError(
            f"Invalid app name '{app_name}'. Must be a valid Python identifier",
            wrapper_class=wrapper_class_name,
            table=table
        )
    
    # Validate model name format (should be valid Python class name)
    if not re.match(r'^[A-Z][a-zA-Z0-9_]*$', model_name):
        raise ModelGenerationError(
            f"Invalid model name '{model_name}'. Must start with uppercase letter and be a valid Python identifier",
            wrapper_class=wrapper_class_name,
            table=table
        )
    
    return app_name.strip(), model_name.strip()


def validate_model_references(wrapper_class: Type) -> None:
    """
    Validate that all model references in field definitions are valid.
    
    Args:
        wrapper_class: The wrapper class to validate
        
    Raises:
        ModelReferenceError: When a model reference cannot be resolved
    """
    if not hasattr(wrapper_class, '_field_definitions'):
        return
    
    for field_name, field_def in wrapper_class._field_definitions.items():
        if field_def.is_relationship and field_def.related_model:
            related_model = field_def.related_model
            
            # Handle string references (ForwardRef)
            if isinstance(related_model, str):
                # String references are valid - Django will resolve them
                continue
            
            # Check if it's a valid model class
            if not hasattr(related_model, '__name__'):
                raise ModelReferenceError(
                    f"Invalid model reference in field '{field_name}': {related_model}",
                    referenced_model=str(related_model)
                )
            
            # For now, we'll assume the reference is valid if it has a name
            # More sophisticated validation could be added here
            # (e.g., checking if it's actually a Django model or wrapper class)


class ModelCache:
    """Cache for generated Django models to avoid regeneration"""
    
    _cache: Dict[Tuple[Type, str], Type[models.Model]] = {}
    
    @classmethod
    def get_or_create_model(cls, wrapper_class: Type, table: str) -> Type[models.Model]:
        """
        Get cached model or create new one.
        
        Args:
            wrapper_class: The wrapper class to generate model from
            table: Table name in format 'app.ModelName'
        
        Returns:
            Type[models.Model]: Generated Django model class
        """
        cache_key = (wrapper_class, table)
        if cache_key not in cls._cache:
            cls._cache[cache_key] = cls._generate_model(wrapper_class, table)
        return cls._cache[cache_key]
    
    @classmethod
    def _generate_model(cls, wrapper_class: Type, table: str) -> Type[models.Model]:
        """
        Generate Django model from wrapper class definition.
        
        Args:
            wrapper_class: The wrapper class containing field definitions
            table: Table name in format 'app.ModelName'
        
        Returns:
            Type[models.Model]: Generated Django model class
            
        Raises:
            ModelGenerationError: When model generation fails
        """
        try:
            # Validate table name format (Requirement 6.4)
            app_name, model_name = validate_table_name(table, wrapper_class.__name__)
            
            # Validate model references (Requirement 6.3)
            validate_model_references(wrapper_class)
            
            # Create model fields from field definitions
            model_fields = {}
            
            if not hasattr(wrapper_class, '_field_definitions'):
                raise ModelGenerationError(
                    f"Wrapper class {wrapper_class.__name__} has no field definitions",
                    wrapper_class=wrapper_class.__name__,
                    table=table
                )
            
            for field_name, field_def in wrapper_class._field_definitions.items():
                try:
                    django_field = field_def.create_django_field()
                    model_fields[field_name] = django_field
                except Exception as e:
                    raise ModelGenerationError(
                        f"Failed to create field '{field_name}': {str(e)}",
                        wrapper_class=wrapper_class.__name__,
                        table=table
                    ) from e
            
            # Process unique_together constraints from UNIQUE group attributes
            unique_together_groups = cls._collect_unique_together_groups(wrapper_class)
            
            # Create model Meta class
            meta_attrs = {
                'app_label': app_name,
                'db_table': table.replace('.', '_').lower()
            }
            
            # Add unique_together if there are any groups
            if unique_together_groups:
                meta_attrs['unique_together'] = unique_together_groups
            
            model_meta = type('Meta', (), meta_attrs)
            
            model_fields['Meta'] = model_meta
            model_fields['__module__'] = wrapper_class.__module__
            
            # Create the Django model class
            django_model = type(model_name, (models.Model,), model_fields)
            
            return django_model
            
        except ModelGenerationError:
            # Re-raise ModelGenerationError as-is
            raise
        except Exception as e:
            # Wrap other exceptions
            raise ModelGenerationError(
                f"Unexpected error generating Django model: {str(e)}",
                wrapper_class=wrapper_class.__name__ if hasattr(wrapper_class, '__name__') else str(wrapper_class),
                table=table
            ) from e
    
    @classmethod
    def _collect_unique_together_groups(cls, wrapper_class: Type) -> list:
        """
        Collect unique_together constraints from UNIQUE group attributes.
        
        Args:
            wrapper_class: The wrapper class to analyze
            
        Returns:
            list: List of tuples representing unique_together constraints
        """
        from .fields import UNIQUE
        
        # Group fields by their UNIQUE group_name
        unique_groups = {}
        
        for field_name, field_def in wrapper_class._field_definitions.items():
            if field_def.field_descriptor:
                # Find UNIQUE attributes with group_name
                for attr in field_def.field_descriptor.attributes:
                    if isinstance(attr, UNIQUE) and attr.group_name:
                        group_name = attr.group_name
                        if group_name not in unique_groups:
                            unique_groups[group_name] = []
                        unique_groups[group_name].append(field_name)
        
        # Convert to list of tuples for Django's unique_together
        unique_together = []
        for group_name, field_names in unique_groups.items():
            if len(field_names) > 1:  # Only create unique_together for multiple fields
                unique_together.append(tuple(sorted(field_names)))
            # Single field groups are handled by individual unique=True
        
        return unique_together
    
    @classmethod
    def clear_cache(cls):
        """Clear the model cache (useful for testing)"""
        cls._cache.clear()
    
    @classmethod
    def get_cache_size(cls) -> int:
        """Get the number of cached models"""
        return len(cls._cache)
    
    @classmethod
    def is_cached(cls, wrapper_class: Type, table: str) -> bool:
        """Check if a model is already cached"""
        cache_key = (wrapper_class, table)
        return cache_key in cls._cache