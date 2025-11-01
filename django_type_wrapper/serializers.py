"""
Type serialization system for Django Type Wrapper.

Each Python type has its own serializer and deserializer for converting
between Python values and serializable formats.
"""

import datetime
import decimal
import uuid
from typing import Union, Any, Dict, Type


class TypeSerializer:
    """Base class for type-specific serialization"""
    
    def serialize(self, value: Any) -> Any:
        """Convert Python value to serializable format"""
        return value  # Default pass-through
    
    def deserialize(self, value: Any, target_type: Type) -> Any:
        """Convert serialized value back to Python type"""
        return value  # Default pass-through


class StringSerializer(TypeSerializer):
    """Serializer for string types"""
    
    def serialize(self, value: str) -> str:
        return value
    
    def deserialize(self, value: Any, target_type: Type) -> str:
        return str(value) if value is not None else None


class IntegerSerializer(TypeSerializer):
    """Serializer for integer types"""
    
    def serialize(self, value: int) -> int:
        return value
    
    def deserialize(self, value: Any, target_type: Type) -> int:
        return int(value) if value is not None else None


class FloatSerializer(TypeSerializer):
    """Serializer for float types"""
    
    def serialize(self, value: float) -> float:
        return value
    
    def deserialize(self, value: Any, target_type: Type) -> float:
        return float(value) if value is not None else None


class BooleanSerializer(TypeSerializer):
    """Serializer for boolean types"""
    
    def serialize(self, value: bool) -> bool:
        return value
    
    def deserialize(self, value: Any, target_type: Type) -> bool:
        return bool(value) if value is not None else None


class DateTimeSerializer(TypeSerializer):
    """Serializer for datetime types"""
    
    def serialize(self, value: datetime.datetime) -> str:
        return value.isoformat()
    
    def deserialize(self, value: Any, target_type: Type) -> datetime.datetime:
        if isinstance(value, str):
            return datetime.datetime.fromisoformat(value)
        return value


class DateSerializer(TypeSerializer):
    """Serializer for date types"""
    
    def serialize(self, value: datetime.date) -> str:
        return value.isoformat()
    
    def deserialize(self, value: Any, target_type: Type) -> datetime.date:
        if isinstance(value, str):
            return datetime.date.fromisoformat(value)
        return value


class TimeSerializer(TypeSerializer):
    """Serializer for time types"""
    
    def serialize(self, value: datetime.time) -> str:
        return value.isoformat()
    
    def deserialize(self, value: Any, target_type: Type) -> datetime.time:
        if isinstance(value, str):
            return datetime.time.fromisoformat(value)
        return value


class UUIDSerializer(TypeSerializer):
    """Serializer for UUID types"""
    
    def serialize(self, value: uuid.UUID) -> str:
        return str(value)
    
    def deserialize(self, value: Any, target_type: Type) -> uuid.UUID:
        if isinstance(value, str):
            return uuid.UUID(value)
        return value


class DecimalSerializer(TypeSerializer):
    """Serializer for Decimal types"""
    
    def serialize(self, value: decimal.Decimal) -> float:
        return float(value)
    
    def deserialize(self, value: Any, target_type: Type) -> decimal.Decimal:
        if isinstance(value, (int, float, str)):
            return decimal.Decimal(str(value))
        return value


class JSONSerializer(TypeSerializer):
    """Serializer for dict/JSON types"""
    
    def serialize(self, value: dict) -> dict:
        return value  # Already JSON-serializable
    
    def deserialize(self, value: Any, target_type: Type) -> dict:
        return value if isinstance(value, dict) else {}


class BytesSerializer(TypeSerializer):
    """Serializer for bytes types"""
    
    def serialize(self, value: bytes) -> str:
        # Convert bytes to base64 string for JSON serialization
        import base64
        return base64.b64encode(value).decode('utf-8')
    
    def deserialize(self, value: Any, target_type: Type) -> bytes:
        if isinstance(value, str):
            import base64
            return base64.b64decode(value.encode('utf-8'))
        return value


class TypeSerializerRegistry:
    """Registry for type-specific serializers"""
    
    _serializers: Dict[Type, TypeSerializer] = {}
    _initialized = False
    
    @classmethod
    def get_serializer(cls, python_type: Type) -> TypeSerializer:
        """Get serializer for Python type"""
        if not cls._initialized:
            cls._initialize_default_serializers()
        
        # Handle Optional types
        if hasattr(python_type, '__origin__') and python_type.__origin__ is Union:
            # Extract non-None type from Optional[Type]
            python_type = next(arg for arg in python_type.__args__ if arg is not type(None))
        
        return cls._serializers.get(python_type, TypeSerializer())
    
    @classmethod
    def get_deserializer(cls, python_type: Type) -> TypeSerializer:
        """Get deserializer for Python type (same as serializer)"""
        return cls.get_serializer(python_type)
    
    @classmethod
    def register_serializer(cls, python_type: Type, serializer: TypeSerializer):
        """Register custom serializer for a type"""
        cls._serializers[python_type] = serializer
    
    @classmethod
    def _initialize_default_serializers(cls):
        """Initialize default serializers for common types"""
        cls._serializers.update({
            str: StringSerializer(),
            int: IntegerSerializer(),
            float: FloatSerializer(),
            bool: BooleanSerializer(),
            datetime.datetime: DateTimeSerializer(),
            datetime.date: DateSerializer(),
            datetime.time: TimeSerializer(),
            uuid.UUID: UUIDSerializer(),
            decimal.Decimal: DecimalSerializer(),
            dict: JSONSerializer(),
            bytes: BytesSerializer(),
        })
        cls._initialized = True