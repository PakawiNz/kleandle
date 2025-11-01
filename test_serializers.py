#!/usr/bin/env python3
"""
Unit tests for type serialization system.

Tests all type-specific serializers, registry functionality,
and edge cases for serialization/deserialization.
"""

import datetime
import decimal
import uuid
import unittest
import base64
from typing import Union, Optional

# Set up Django settings for testing
import os
import django
from django.conf import settings

if not settings.configured:
    settings.configure(
        DEBUG=True,
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': ':memory:',
            }
        },
        INSTALLED_APPS=[
            'django.contrib.contenttypes',
            'django.contrib.auth',
        ],
        SECRET_KEY='test-secret-key',
    )
    django.setup()

from django_type_wrapper.serializers import (
    TypeSerializer, StringSerializer, IntegerSerializer, FloatSerializer,
    BooleanSerializer, DateTimeSerializer, DateSerializer, TimeSerializer,
    UUIDSerializer, DecimalSerializer, JSONSerializer, BytesSerializer,
    TypeSerializerRegistry
)


class TestBaseTypeSerializer(unittest.TestCase):
    """Test base TypeSerializer class"""
    
    def test_base_serializer_pass_through(self):
        """Test that base serializer passes values through unchanged"""
        serializer = TypeSerializer()
        
        test_values = ["test", 123, 45.67, True, None]
        for value in test_values:
            with self.subTest(value=value):
                self.assertEqual(serializer.serialize(value), value)
                self.assertEqual(serializer.deserialize(value, str), value)


class TestStringSerializer(unittest.TestCase):
    """Test StringSerializer"""
    
    def setUp(self):
        self.serializer = StringSerializer()
    
    def test_serialize_string(self):
        """Test string serialization"""
        test_cases = [
            "hello world",
            "",
            "unicode: 你好",
            "special chars: !@#$%^&*()",
        ]
        
        for value in test_cases:
            with self.subTest(value=value):
                result = self.serializer.serialize(value)
                self.assertEqual(result, value)
                self.assertIsInstance(result, str)
    
    def test_deserialize_string(self):
        """Test string deserialization"""
        test_cases = [
            ("hello", "hello"),
            (123, "123"),
            (45.67, "45.67"),
            (True, "True"),
            (None, None),
        ]
        
        for input_value, expected in test_cases:
            with self.subTest(input_value=input_value):
                result = self.serializer.deserialize(input_value, str)
                self.assertEqual(result, expected)


class TestIntegerSerializer(unittest.TestCase):
    """Test IntegerSerializer"""
    
    def setUp(self):
        self.serializer = IntegerSerializer()
    
    def test_serialize_integer(self):
        """Test integer serialization"""
        test_cases = [0, 1, -1, 999999, -999999]
        
        for value in test_cases:
            with self.subTest(value=value):
                result = self.serializer.serialize(value)
                self.assertEqual(result, value)
                self.assertIsInstance(result, int)
    
    def test_deserialize_integer(self):
        """Test integer deserialization"""
        test_cases = [
            (123, 123),
            ("456", 456),
            (78.9, 78),
            (True, 1),
            (False, 0),
            (None, None),
        ]
        
        for input_value, expected in test_cases:
            with self.subTest(input_value=input_value):
                result = self.serializer.deserialize(input_value, int)
                self.assertEqual(result, expected)
    
    def test_deserialize_invalid_integer(self):
        """Test integer deserialization with invalid input"""
        with self.assertRaises(ValueError):
            self.serializer.deserialize("not_a_number", int)


class TestFloatSerializer(unittest.TestCase):
    """Test FloatSerializer"""
    
    def setUp(self):
        self.serializer = FloatSerializer()
    
    def test_serialize_float(self):
        """Test float serialization"""
        test_cases = [0.0, 1.5, -2.7, 3.14159, 1e10, -1e-5]
        
        for value in test_cases:
            with self.subTest(value=value):
                result = self.serializer.serialize(value)
                self.assertEqual(result, value)
                self.assertIsInstance(result, float)
    
    def test_deserialize_float(self):
        """Test float deserialization"""
        test_cases = [
            (1.23, 1.23),
            ("4.56", 4.56),
            (789, 789.0),
            (True, 1.0),
            (False, 0.0),
            (None, None),
        ]
        
        for input_value, expected in test_cases:
            with self.subTest(input_value=input_value):
                result = self.serializer.deserialize(input_value, float)
                self.assertEqual(result, expected)


class TestBooleanSerializer(unittest.TestCase):
    """Test BooleanSerializer"""
    
    def setUp(self):
        self.serializer = BooleanSerializer()
    
    def test_serialize_boolean(self):
        """Test boolean serialization"""
        test_cases = [True, False]
        
        for value in test_cases:
            with self.subTest(value=value):
                result = self.serializer.serialize(value)
                self.assertEqual(result, value)
                self.assertIsInstance(result, bool)
    
    def test_deserialize_boolean(self):
        """Test boolean deserialization"""
        test_cases = [
            (True, True),
            (False, False),
            (1, True),
            (0, False),
            ("true", True),
            ("", False),
            ([], False),
            ([1], True),
            (None, None),
        ]
        
        for input_value, expected in test_cases:
            with self.subTest(input_value=input_value):
                result = self.serializer.deserialize(input_value, bool)
                self.assertEqual(result, expected)


class TestDateTimeSerializer(unittest.TestCase):
    """Test DateTimeSerializer"""
    
    def setUp(self):
        self.serializer = DateTimeSerializer()
    
    def test_serialize_datetime(self):
        """Test datetime serialization"""
        test_cases = [
            datetime.datetime(2023, 1, 1, 12, 0, 0),
            datetime.datetime(2023, 12, 31, 23, 59, 59),
            datetime.datetime.now(),
        ]
        
        for value in test_cases:
            with self.subTest(value=value):
                result = self.serializer.serialize(value)
                self.assertEqual(result, value.isoformat())
                self.assertIsInstance(result, str)
    
    def test_deserialize_datetime(self):
        """Test datetime deserialization"""
        dt = datetime.datetime(2023, 6, 15, 14, 30, 45)
        iso_string = dt.isoformat()
        
        # Test string deserialization
        result = self.serializer.deserialize(iso_string, datetime.datetime)
        self.assertEqual(result, dt)
        
        # Test pass-through for datetime objects
        result = self.serializer.deserialize(dt, datetime.datetime)
        self.assertEqual(result, dt)
    
    def test_deserialize_datetime_with_microseconds(self):
        """Test datetime deserialization with microseconds"""
        dt = datetime.datetime(2023, 6, 15, 14, 30, 45, 123456)
        iso_string = dt.isoformat()
        
        result = self.serializer.deserialize(iso_string, datetime.datetime)
        self.assertEqual(result, dt)


class TestDateSerializer(unittest.TestCase):
    """Test DateSerializer"""
    
    def setUp(self):
        self.serializer = DateSerializer()
    
    def test_serialize_date(self):
        """Test date serialization"""
        test_cases = [
            datetime.date(2023, 1, 1),
            datetime.date(2023, 12, 31),
            datetime.date.today(),
        ]
        
        for value in test_cases:
            with self.subTest(value=value):
                result = self.serializer.serialize(value)
                self.assertEqual(result, value.isoformat())
                self.assertIsInstance(result, str)
    
    def test_deserialize_date(self):
        """Test date deserialization"""
        date_obj = datetime.date(2023, 6, 15)
        iso_string = date_obj.isoformat()
        
        # Test string deserialization
        result = self.serializer.deserialize(iso_string, datetime.date)
        self.assertEqual(result, date_obj)
        
        # Test pass-through for date objects
        result = self.serializer.deserialize(date_obj, datetime.date)
        self.assertEqual(result, date_obj)


class TestTimeSerializer(unittest.TestCase):
    """Test TimeSerializer"""
    
    def setUp(self):
        self.serializer = TimeSerializer()
    
    def test_serialize_time(self):
        """Test time serialization"""
        test_cases = [
            datetime.time(0, 0, 0),
            datetime.time(12, 30, 45),
            datetime.time(23, 59, 59),
        ]
        
        for value in test_cases:
            with self.subTest(value=value):
                result = self.serializer.serialize(value)
                self.assertEqual(result, value.isoformat())
                self.assertIsInstance(result, str)
    
    def test_deserialize_time(self):
        """Test time deserialization"""
        time_obj = datetime.time(14, 30, 45)
        iso_string = time_obj.isoformat()
        
        # Test string deserialization
        result = self.serializer.deserialize(iso_string, datetime.time)
        self.assertEqual(result, time_obj)
        
        # Test pass-through for time objects
        result = self.serializer.deserialize(time_obj, datetime.time)
        self.assertEqual(result, time_obj)


class TestUUIDSerializer(unittest.TestCase):
    """Test UUIDSerializer"""
    
    def setUp(self):
        self.serializer = UUIDSerializer()
    
    def test_serialize_uuid(self):
        """Test UUID serialization"""
        test_uuid = uuid.uuid4()
        
        result = self.serializer.serialize(test_uuid)
        self.assertEqual(result, str(test_uuid))
        self.assertIsInstance(result, str)
    
    def test_deserialize_uuid(self):
        """Test UUID deserialization"""
        test_uuid = uuid.uuid4()
        uuid_string = str(test_uuid)
        
        # Test string deserialization
        result = self.serializer.deserialize(uuid_string, uuid.UUID)
        self.assertEqual(result, test_uuid)
        
        # Test pass-through for UUID objects
        result = self.serializer.deserialize(test_uuid, uuid.UUID)
        self.assertEqual(result, test_uuid)
    
    def test_deserialize_invalid_uuid(self):
        """Test UUID deserialization with invalid input"""
        with self.assertRaises(ValueError):
            self.serializer.deserialize("not-a-uuid", uuid.UUID)


class TestDecimalSerializer(unittest.TestCase):
    """Test DecimalSerializer"""
    
    def setUp(self):
        self.serializer = DecimalSerializer()
    
    def test_serialize_decimal(self):
        """Test Decimal serialization"""
        test_cases = [
            decimal.Decimal('0'),
            decimal.Decimal('123.45'),
            decimal.Decimal('-67.89'),
            decimal.Decimal('0.001'),
        ]
        
        for value in test_cases:
            with self.subTest(value=value):
                result = self.serializer.serialize(value)
                self.assertEqual(result, float(value))
                self.assertIsInstance(result, float)
    
    def test_deserialize_decimal(self):
        """Test Decimal deserialization"""
        test_cases = [
            (123, decimal.Decimal('123')),
            (45.67, decimal.Decimal('45.67')),
            ("89.12", decimal.Decimal('89.12')),
        ]
        
        for input_value, expected in test_cases:
            with self.subTest(input_value=input_value):
                result = self.serializer.deserialize(input_value, decimal.Decimal)
                self.assertEqual(result, expected)


class TestJSONSerializer(unittest.TestCase):
    """Test JSONSerializer"""
    
    def setUp(self):
        self.serializer = JSONSerializer()
    
    def test_serialize_dict(self):
        """Test dict serialization"""
        test_cases = [
            {},
            {"key": "value"},
            {"nested": {"dict": True}},
            {"list": [1, 2, 3]},
        ]
        
        for value in test_cases:
            with self.subTest(value=value):
                result = self.serializer.serialize(value)
                self.assertEqual(result, value)
                self.assertIsInstance(result, dict)
    
    def test_deserialize_dict(self):
        """Test dict deserialization"""
        test_dict = {"key": "value", "number": 123}
        
        # Test dict pass-through
        result = self.serializer.deserialize(test_dict, dict)
        self.assertEqual(result, test_dict)
        
        # Test non-dict input
        result = self.serializer.deserialize("not a dict", dict)
        self.assertEqual(result, {})


class TestBytesSerializer(unittest.TestCase):
    """Test BytesSerializer"""
    
    def setUp(self):
        self.serializer = BytesSerializer()
    
    def test_serialize_bytes(self):
        """Test bytes serialization"""
        test_cases = [
            b"hello world",
            b"",
            b"\x00\x01\x02\x03",
            "test string".encode('utf-8'),
        ]
        
        for value in test_cases:
            with self.subTest(value=value):
                result = self.serializer.serialize(value)
                expected = base64.b64encode(value).decode('utf-8')
                self.assertEqual(result, expected)
                self.assertIsInstance(result, str)
    
    def test_deserialize_bytes(self):
        """Test bytes deserialization"""
        test_bytes = b"hello world"
        encoded = base64.b64encode(test_bytes).decode('utf-8')
        
        # Test string deserialization
        result = self.serializer.deserialize(encoded, bytes)
        self.assertEqual(result, test_bytes)
        
        # Test pass-through for bytes objects
        result = self.serializer.deserialize(test_bytes, bytes)
        self.assertEqual(result, test_bytes)
    
    def test_serialize_deserialize_round_trip(self):
        """Test bytes serialization/deserialization round trip"""
        test_cases = [
            b"simple text",
            b"\x00\x01\x02\x03\xff\xfe\xfd",
            "unicode: 你好".encode('utf-8'),
        ]
        
        for original in test_cases:
            with self.subTest(original=original):
                serialized = self.serializer.serialize(original)
                deserialized = self.serializer.deserialize(serialized, bytes)
                self.assertEqual(deserialized, original)


class TestTypeSerializerRegistry(unittest.TestCase):
    """Test TypeSerializerRegistry"""
    
    def setUp(self):
        # Reset registry for clean tests
        TypeSerializerRegistry._serializers = {}
        TypeSerializerRegistry._initialized = False
    
    def test_get_serializer_initialization(self):
        """Test that registry initializes default serializers"""
        # Registry should be empty initially
        self.assertFalse(TypeSerializerRegistry._initialized)
        
        # Getting a serializer should trigger initialization
        serializer = TypeSerializerRegistry.get_serializer(str)
        self.assertTrue(TypeSerializerRegistry._initialized)
        self.assertIsInstance(serializer, StringSerializer)
    
    def test_get_serializer_for_all_types(self):
        """Test getting serializers for all supported types"""
        type_serializer_map = {
            str: StringSerializer,
            int: IntegerSerializer,
            float: FloatSerializer,
            bool: BooleanSerializer,
            datetime.datetime: DateTimeSerializer,
            datetime.date: DateSerializer,
            datetime.time: TimeSerializer,
            uuid.UUID: UUIDSerializer,
            decimal.Decimal: DecimalSerializer,
            dict: JSONSerializer,
            bytes: BytesSerializer,
        }
        
        for python_type, expected_serializer_class in type_serializer_map.items():
            with self.subTest(python_type=python_type):
                serializer = TypeSerializerRegistry.get_serializer(python_type)
                self.assertIsInstance(serializer, expected_serializer_class)
    
    def test_get_serializer_for_optional_types(self):
        """Test getting serializers for Optional types"""
        # Test Optional[str]
        serializer = TypeSerializerRegistry.get_serializer(Optional[str])
        self.assertIsInstance(serializer, StringSerializer)
        
        # Test Union[int, None]
        serializer = TypeSerializerRegistry.get_serializer(Union[int, None])
        self.assertIsInstance(serializer, IntegerSerializer)
    
    def test_get_serializer_for_unknown_type(self):
        """Test getting serializer for unknown type returns base serializer"""
        serializer = TypeSerializerRegistry.get_serializer(complex)
        self.assertIsInstance(serializer, TypeSerializer)
        self.assertNotIsInstance(serializer, StringSerializer)
    
    def test_register_custom_serializer(self):
        """Test registering custom serializer"""
        class CustomSerializer(TypeSerializer):
            def serialize(self, value):
                return f"custom:{value}"
        
        custom_serializer = CustomSerializer()
        TypeSerializerRegistry.register_serializer(complex, custom_serializer)
        
        # Should return our custom serializer
        retrieved = TypeSerializerRegistry.get_serializer(complex)
        self.assertIs(retrieved, custom_serializer)
    
    def test_get_deserializer_same_as_serializer(self):
        """Test that get_deserializer returns same as get_serializer"""
        for python_type in [str, int, float, bool, datetime.datetime]:
            with self.subTest(python_type=python_type):
                serializer = TypeSerializerRegistry.get_serializer(python_type)
                deserializer = TypeSerializerRegistry.get_deserializer(python_type)
                self.assertIs(serializer, deserializer)


class TestSerializationEdgeCases(unittest.TestCase):
    """Test edge cases and error conditions"""
    
    def test_none_values(self):
        """Test serialization/deserialization of None values"""
        serializers = [
            StringSerializer(),
            IntegerSerializer(),
            FloatSerializer(),
            BooleanSerializer(),
        ]
        
        for serializer in serializers:
            with self.subTest(serializer=type(serializer).__name__):
                # Serializing None should work (pass-through)
                result = serializer.serialize(None)
                self.assertIsNone(result)
                
                # Deserializing None should return None
                result = serializer.deserialize(None, str)
                self.assertIsNone(result)
    
    def test_type_conversion_errors(self):
        """Test handling of type conversion errors"""
        int_serializer = IntegerSerializer()
        float_serializer = FloatSerializer()
        
        # These should raise ValueError
        with self.assertRaises(ValueError):
            int_serializer.deserialize("not_a_number", int)
        
        with self.assertRaises(ValueError):
            float_serializer.deserialize("not_a_float", float)
    
    def test_datetime_parsing_errors(self):
        """Test handling of datetime parsing errors"""
        dt_serializer = DateTimeSerializer()
        date_serializer = DateSerializer()
        time_serializer = TimeSerializer()
        
        # These should raise ValueError for invalid formats
        with self.assertRaises(ValueError):
            dt_serializer.deserialize("not-a-datetime", datetime.datetime)
        
        with self.assertRaises(ValueError):
            date_serializer.deserialize("not-a-date", datetime.date)
        
        with self.assertRaises(ValueError):
            time_serializer.deserialize("not-a-time", datetime.time)


def run_all_tests():
    """Run all serialization system unit tests"""
    print("Running Serialization System Unit Tests")
    print("=" * 50)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    test_classes = [
        TestBaseTypeSerializer,
        TestStringSerializer,
        TestIntegerSerializer,
        TestFloatSerializer,
        TestBooleanSerializer,
        TestDateTimeSerializer,
        TestDateSerializer,
        TestTimeSerializer,
        TestUUIDSerializer,
        TestDecimalSerializer,
        TestJSONSerializer,
        TestBytesSerializer,
        TestTypeSerializerRegistry,
        TestSerializationEdgeCases,
    ]
    
    for test_class in test_classes:
        tests = loader.loadTestsFromTestCase(test_class)
        suite.addTests(tests)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("=" * 50)
    if result.wasSuccessful():
        print("✅ All serialization system unit tests passed!")
        return True
    else:
        print(f"❌ {len(result.failures)} test(s) failed, {len(result.errors)} error(s)")
        return False


if __name__ == "__main__":
    run_all_tests()