"""
Custom exception classes for Django Type Wrapper system.
"""


class UnsupportedTypeError(Exception):
    """Raised when a type hint cannot be mapped to a Django field (Requirement 6.1)"""
    
    def __init__(self, message: str, field_name: str = None, wrapper_class: str = None):
        self.field_name = field_name
        self.wrapper_class = wrapper_class
        super().__init__(self._format_message(message))
    
    def _format_message(self, message: str) -> str:
        parts = [message]
        if self.field_name:
            parts.append(f"Field: {self.field_name}")
        if self.wrapper_class:
            parts.append(f"Class: {self.wrapper_class}")
        return " | ".join(parts)


class InvalidFieldAttributeError(Exception):
    """Raised when field attributes are incompatible (Requirement 6.2)"""
    
    def __init__(self, message: str, field_name: str = None, conflicting_attributes: list = None):
        self.field_name = field_name
        self.conflicting_attributes = conflicting_attributes or []
        super().__init__(self._format_message(message))
    
    def _format_message(self, message: str) -> str:
        parts = [message]
        if self.field_name:
            parts.append(f"Field: {self.field_name}")
        if self.conflicting_attributes:
            parts.append(f"Conflicting attributes: {', '.join(map(str, self.conflicting_attributes))}")
        return " | ".join(parts)


class ModelGenerationError(Exception):
    """Raised when Django model creation fails (Requirement 6.4)"""
    
    def __init__(self, message: str, wrapper_class: str = None, table: str = None):
        self.wrapper_class = wrapper_class
        self.table = table
        super().__init__(self._format_message(message))
    
    def _format_message(self, message: str) -> str:
        parts = [message]
        if self.wrapper_class:
            parts.append(f"Wrapper class: {self.wrapper_class}")
        if self.table:
            parts.append(f"Table: {self.table}")
        return " | ".join(parts)


class ModelReferenceError(Exception):
    """Raised when a model reference cannot be resolved (Requirement 6.3)"""
    
    def __init__(self, message: str, referenced_model: str = None, suggestions: list = None):
        self.referenced_model = referenced_model
        self.suggestions = suggestions or []
        super().__init__(self._format_message(message))
    
    def _format_message(self, message: str) -> str:
        parts = [message]
        if self.referenced_model:
            parts.append(f"Referenced model: {self.referenced_model}")
        if self.suggestions:
            parts.append(f"Suggestions: {', '.join(self.suggestions)}")
        return " | ".join(parts)