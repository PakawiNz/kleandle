#!/usr/bin/env python3
"""
Unit tests for type hint parsing system.

Tests all supported Python type mappings, Optional type handling,
relationship type detection, and error cases with unsupported types.
"""

import datetime
import decimal
import uuid
import unittest
from typing import Union, List, Optional, ForwardRef
from django.db import models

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

from django_type_wrapper.type_parser import (
    parse_type_hint, parse_base_type, is_optional, get_optional_inner_type,
    is_list_type, get_list_inner_type, is_model_class, TYPE_MAPPING
)
from django_type_wrapper.exceptions import UnsupportedTypeError


class TestBasicTypeMappings(unittest.TestCase):
    """Test all supported Python type mappings (Requirements 1.1, 1.2)"""
    
    def test_string_type_mapping(self):
        """Test str -> CharField mapping"""
        django_field, is_optional, related_model = parse_type_hint(str, 'test_field')
        self.assertEqual(django_field, models.CharField)
        self.assertFalse(is_optional)
        self.assertIsNone(related_model)
    
    def test_integer_type_mapping(self):
        """Test int -> IntegerField mapping"""
        django_field, is_optional, related_model = parse_type_hint(int, 'test_field')
        self.assertEqual(django_field, models.IntegerField)
        self.assertFalse(is_optional)
        self.assertIsNone(related_model)
    
    def test_float_type_mapping(self):
        """Test float -> FloatField mapping"""
        django_field, is_optional, related_model = parse_type_hint(float, 'test_field')
        self.assertEqual(django_field, models.FloatField)
        self.assertFalse(is_optional)
        self.assertIsNone(related_model)
    
    def test_boolean_type_mapping(self):
        """Test bool -> BooleanField mapping"""
        django_field, is_optional, related_model = parse_type_hint(bool, 'test_field')
        self.assertEqual(django_field, models.BooleanField)
        self.assertFalse(is_optional)
        self.assertIsNone(related_model)
    
    def test_datetime_type_mapping(self):
        """Test datetime.datetime -> DateTimeField mapping"""
        django_field, is_optional, related_model = parse_type_hint(datetime.datetime, 'test_field')
        self.assertEqual(django_field, models.DateTimeField)
        self.assertFalse(is_optional)
        self.assertIsNone(related_model)
    
    def test_date_type_mapping(self):
        """Test datetime.date -> DateField mapping"""
        django_field, is_optional, related_model = parse_type_hint(datetime.date, 'test_field')
        self.assertEqual(django_field, models.DateField)
        self.assertFalse(is_optional)
        self.assertIsNone(related_model)
    
    def test_time_type_mapping(self):
        """Test datetime.time -> TimeField mapping"""
        django_field, is_optional, related_model = parse_type_hint(datetime.time, 'test_field')
        self.assertEqual(django_field, models.TimeField)
        self.assertFalse(is_optional)
        self.assertIsNone(related_model)
    
    def test_uuid_type_mapping(self):
        """Test uuid.UUID -> UUIDField mapping"""
        django_field, is_optional, related_model = parse_type_hint(uuid.UUID, 'test_field')
        self.assertEqual(django_field, models.UUIDField)
        self.assertFalse(is_optional)
        self.assertIsNone(related_model)
    
    def test_decimal_type_mapping(self):
        """Test decimal.Decimal -> DecimalField mapping"""
        django_field, is_optional, related_model = parse_type_hint(decimal.Decimal, 'test_field')
        self.assertEqual(django_field, models.DecimalField)
        self.assertFalse(is_optional)
        self.assertIsNone(related_model)
    
    def test_dict_type_mapping(self):
        """Test dict -> JSONField mapping"""
        django_field, is_optional, related_model = parse_type_hint(dict, 'test_field')
        self.assertEqual(django_field, models.JSONField)
        self.assertFalse(is_optional)
        self.assertIsNone(related_model)
    
    def test_bytes_type_mapping(self):
        """Test bytes -> BinaryField mapping"""
        django_field, is_optional, related_model = parse_type_hint(bytes, 'test_field')
        self.assertEqual(django_field, models.BinaryField)
        self.assertFalse(is_optional)
        self.assertIsNone(related_model)
    
    def test_parse_base_type_function(self):
        """Test parse_base_type function directly"""
        # Test all supported types
        for python_type, expected_django_field in TYPE_MAPPING.items():
            with self.subTest(python_type=python_type):
                result = parse_base_type(python_type)
                self.assertEqual(result, expected_django_field)
        
        # Test unsupported type
        result = parse_base_type(complex)
        self.assertIsNone(result)


class TestOptionalTypeHandling(unittest.TestCase):
    """Test Optional type handling (Requirement 1.3)"""
    
    def test_is_optional_function(self):
        """Test is_optional function with various type hints"""
        # Test Optional[str] (which is Union[str, None])
        self.assertTrue(is_optional(Optional[str]))
        self.assertTrue(is_optional(Union[str, None]))
        self.assertTrue(is_optional(Union[None, str]))  # Order shouldn't matter
        
        # Test non-optional types
        self.assertFalse(is_optional(str))
        self.assertFalse(is_optional(int))
        self.assertFalse(is_optional(Union[str, int]))  # Union without None
    
    def test_get_optional_inner_type_function(self):
        """Test get_optional_inner_type function"""
        # Test Optional[str]
        inner_type = get_optional_inner_type(Optional[str])
        self.assertEqual(inner_type, str)
        
        # Test Union[int, None]
        inner_type = get_optional_inner_type(Union[int, None])
        self.assertEqual(inner_type, int)
        
        # Test Union[None, float]
        inner_type = get_optional_inner_type(Union[None, float])
        self.assertEqual(inner_type, float)
        
        # Test non-optional type (should return as-is)
        inner_type = get_optional_inner_type(str)
        self.assertEqual(inner_type, str)
    
    def test_optional_string_parsing(self):
        """Test Optional[str] parsing"""
        django_field, is_optional, related_model = parse_type_hint(Optional[str], 'test_field')
        self.assertEqual(django_field, models.CharField)
        self.assertTrue(is_optional)
        self.assertIsNone(related_model)
    
    def test_optional_integer_parsing(self):
        """Test Optional[int] parsing"""
        django_field, is_optional, related_model = parse_type_hint(Optional[int], 'test_field')
        self.assertEqual(django_field, models.IntegerField)
        self.assertTrue(is_optional)
        self.assertIsNone(related_model)
    
    def test_optional_datetime_parsing(self):
        """Test Optional[datetime.datetime] parsing"""
        django_field, is_optional, related_model = parse_type_hint(Optional[datetime.datetime], 'test_field')
        self.assertEqual(django_field, models.DateTimeField)
        self.assertTrue(is_optional)
        self.assertIsNone(related_model)
    
    def test_optional_uuid_parsing(self):
        """Test Optional[uuid.UUID] parsing"""
        django_field, is_optional, related_model = parse_type_hint(Optional[uuid.UUID], 'test_field')
        self.assertEqual(django_field, models.UUIDField)
        self.assertTrue(is_optional)
        self.assertIsNone(related_model)
    
    def test_optional_dict_parsing(self):
        """Test Optional[dict] parsing"""
        django_field, is_optional, related_model = parse_type_hint(Optional[dict], 'test_field')
        self.assertEqual(django_field, models.JSONField)
        self.assertTrue(is_optional)
        self.assertIsNone(related_model)
    
    def test_union_with_none_parsing(self):
        """Test Union[Type, None] parsing (equivalent to Optional[Type])"""
        django_field, is_optional, related_model = parse_type_hint(Union[str, None], 'test_field')
        self.assertEqual(django_field, models.CharField)
        self.assertTrue(is_optional)
        self.assertIsNone(related_model)


class TestRelationshipTypeDetection(unittest.TestCase):
    """Test relationship type detection (Requirements 4.2, 4.3)"""
    
    def setUp(self):
        """Set up test model classes"""
        # Create a mock Django model for testing
        class TestModel(models.Model):
            name = models.CharField(max_length=50)
            
            class Meta:
                app_label = 'test'
        
        self.TestModel = TestModel
        
        # Create a mock wrapper class for testing
        class TestWrapper:
            _field_definitions = {}
        
        self.TestWrapper = TestWrapper
    
    def test_is_model_class_with_django_model(self):
        """Test is_model_class function with Django model"""
        self.assertTrue(is_model_class(self.TestModel))
    
    def test_is_model_class_with_wrapper_class(self):
        """Test is_model_class function with wrapper class"""
        self.assertTrue(is_model_class(self.TestWrapper))
    
    def test_is_model_class_with_non_model(self):
        """Test is_model_class function with non-model class"""
        self.assertFalse(is_model_class(str))
        self.assertFalse(is_model_class(int))
        self.assertFalse(is_model_class(dict))
    
    def test_is_model_class_with_forward_ref(self):
        """Test is_model_class function with ForwardRef"""
        forward_ref = ForwardRef('TestModel')
        self.assertTrue(is_model_class(forward_ref))
    
    def test_is_list_type_function(self):
        """Test is_list_type function"""
        self.assertTrue(is_list_type(List[str]))
        self.assertTrue(is_list_type(list))
        self.assertFalse(is_list_type(str))
        self.assertFalse(is_list_type(dict))
    
    def test_get_list_inner_type_function(self):
        """Test get_list_inner_type function"""
        inner_type = get_list_inner_type(List[str])
        self.assertEqual(inner_type, str)
        
        inner_type = get_list_inner_type(List[int])
        self.assertEqual(inner_type, int)
        
        # Test error case
        with self.assertRaises(ValueError):
            get_list_inner_type(str)  # Not a list type
    
    def test_foreign_key_detection(self):
        """Test foreign key relationship detection (Requirement 4.2)"""
        django_field, is_optional, related_model = parse_type_hint(self.TestModel, 'test_field')
        self.assertEqual(django_field, models.ForeignKey)
        self.assertFalse(is_optional)
        self.assertEqual(related_model, self.TestModel)
    
    def test_foreign_key_with_wrapper_class(self):
        """Test foreign key with wrapper class"""
        django_field, is_optional, related_model = parse_type_hint(self.TestWrapper, 'test_field')
        self.assertEqual(django_field, models.ForeignKey)
        self.assertFalse(is_optional)
        self.assertEqual(related_model, self.TestWrapper)
    
    def test_many_to_many_detection(self):
        """Test many-to-many relationship detection (Requirement 4.3)"""
        django_field, is_optional, related_model = parse_type_hint(List[self.TestModel], 'test_field')
        self.assertEqual(django_field, models.ManyToManyField)
        self.assertFalse(is_optional)
        self.assertEqual(related_model, self.TestModel)
    
    def test_many_to_many_with_wrapper_class(self):
        """Test many-to-many with wrapper class"""
        django_field, is_optional, related_model = parse_type_hint(List[self.TestWrapper], 'test_field')
        self.assertEqual(django_field, models.ManyToManyField)
        self.assertFalse(is_optional)
        self.assertEqual(related_model, self.TestWrapper)
    
    def test_forward_ref_foreign_key(self):
        """Test foreign key with ForwardRef"""
        forward_ref = ForwardRef('TestModel')
        django_field, is_optional, related_model = parse_type_hint(forward_ref, 'test_field')
        self.assertEqual(django_field, models.ForeignKey)
        self.assertFalse(is_optional)
        self.assertEqual(related_model, 'TestModel')  # ForwardRef returns string
    
    def test_forward_ref_many_to_many(self):
        """Test many-to-many with ForwardRef"""
        forward_ref = ForwardRef('TestModel')
        django_field, is_optional, related_model = parse_type_hint(List[forward_ref], 'test_field')
        self.assertEqual(django_field, models.ManyToManyField)
        self.assertFalse(is_optional)
        self.assertEqual(related_model, 'TestModel')  # ForwardRef returns string
    
    def test_optional_foreign_key(self):
        """Test optional foreign key relationship"""
        django_field, is_optional, related_model = parse_type_hint(Optional[self.TestModel], 'test_field')
        self.assertEqual(django_field, models.ForeignKey)
        self.assertTrue(is_optional)
        self.assertEqual(related_model, self.TestModel)


class TestErrorCases(unittest.TestCase):
    """Test error cases with unsupported types (Requirement 6.1)"""
    
    def test_unsupported_basic_type(self):
        """Test error for unsupported basic type"""
        with self.assertRaises(UnsupportedTypeError) as context:
            parse_type_hint(complex, 'test_field', 'TestClass')
        
        error = context.exception
        self.assertIn('Unsupported type hint: <class \'complex\'>', str(error))
        self.assertEqual(error.field_name, 'test_field')
        self.assertEqual(error.wrapper_class, 'TestClass')
    
    def test_unsupported_type_with_suggestions(self):
        """Test error message includes supported types"""
        with self.assertRaises(UnsupportedTypeError) as context:
            parse_type_hint(frozenset, 'test_field')
        
        error_message = str(context.exception)
        self.assertIn('Supported types:', error_message)
        self.assertIn('str', error_message)
        self.assertIn('int', error_message)
        self.assertIn('bool', error_message)
    
    def test_list_with_unsupported_inner_type(self):
        """Test error for List with unsupported inner type"""
        with self.assertRaises(UnsupportedTypeError) as context:
            parse_type_hint(List[complex], 'test_field', 'TestClass')
        
        error = context.exception
        self.assertIn('List type must contain model class', str(error))
        self.assertEqual(error.field_name, 'test_field')
        self.assertEqual(error.wrapper_class, 'TestClass')
    
    def test_list_with_basic_type(self):
        """Test error for List with basic type (not model)"""
        with self.assertRaises(UnsupportedTypeError) as context:
            parse_type_hint(List[str], 'test_field')
        
        error_message = str(context.exception)
        self.assertIn('List type must contain model class, got <class \'str\'>', error_message)
    
    def test_list_with_suggestions(self):
        """Test error message includes suggestions for List types"""
        class NonModelClass:
            pass
        
        with self.assertRaises(UnsupportedTypeError) as context:
            parse_type_hint(List[NonModelClass], 'test_field')
        
        error_message = str(context.exception)
        self.assertIn('Ensure NonModelClass is a Django model or wrapper class', error_message)
    
    def test_optional_unsupported_type(self):
        """Test error for Optional with unsupported type"""
        with self.assertRaises(UnsupportedTypeError) as context:
            parse_type_hint(Optional[complex], 'test_field', 'TestClass')
        
        error = context.exception
        self.assertIn('Unsupported type hint: <class \'complex\'>', str(error))
        self.assertEqual(error.field_name, 'test_field')
        self.assertEqual(error.wrapper_class, 'TestClass')
    
    def test_invalid_list_type(self):
        """Test error for invalid List type annotation"""
        # Create a mock type that looks like List but has no args
        class MockListType:
            def __class_getitem__(cls, item):
                return cls
        
        # This should trigger the ValueError in get_list_inner_type
        with self.assertRaises(UnsupportedTypeError) as context:
            # We need to mock the is_list_type to return True for this test
            import django_type_wrapper.type_parser as parser
            original_is_list = parser.is_list_type
            original_get_inner = parser.get_list_inner_type
            
            def mock_is_list(hint):
                return hint == MockListType
            
            def mock_get_inner(hint):
                if hint == MockListType:
                    raise ValueError("Cannot extract inner type")
                return original_get_inner(hint)
            
            parser.is_list_type = mock_is_list
            parser.get_list_inner_type = mock_get_inner
            
            try:
                parse_type_hint(MockListType, 'test_field', 'TestClass')
            finally:
                # Restore original functions
                parser.is_list_type = original_is_list
                parser.get_list_inner_type = original_get_inner
        
        error = context.exception
        self.assertIn('Invalid List type annotation', str(error))
        self.assertEqual(error.field_name, 'test_field')
        self.assertEqual(error.wrapper_class, 'TestClass')
    
    def test_error_context_formatting(self):
        """Test that error messages include proper context"""
        with self.assertRaises(UnsupportedTypeError) as context:
            parse_type_hint(set, 'my_field', 'MyWrapperClass')
        
        error_message = str(context.exception)
        self.assertIn('Field: my_field', error_message)
        self.assertIn('Class: MyWrapperClass', error_message)
    
    def test_error_without_context(self):
        """Test error message without field name or class context"""
        with self.assertRaises(UnsupportedTypeError) as context:
            parse_type_hint(tuple, 'test_field')
        
        error = context.exception
        self.assertEqual(error.field_name, 'test_field')
        self.assertIsNone(error.wrapper_class)
    
    def test_generic_exception_wrapping(self):
        """Test that generic exceptions are wrapped in UnsupportedTypeError"""
        # Mock a function that raises a generic exception
        import django_type_wrapper.type_parser as parser
        original_parse_base = parser.parse_base_type
        
        def mock_parse_base(hint):
            if hint == str:
                raise RuntimeError("Mock error")
            return original_parse_base(hint)
        
        parser.parse_base_type = mock_parse_base
        
        try:
            with self.assertRaises(UnsupportedTypeError) as context:
                parse_type_hint(str, 'test_field', 'TestClass')
            
            error = context.exception
            self.assertIn('Error parsing type hint', str(error))
            self.assertEqual(error.field_name, 'test_field')
            self.assertEqual(error.wrapper_class, 'TestClass')
            self.assertIsInstance(error.__cause__, RuntimeError)
        finally:
            # Restore original function
            parser.parse_base_type = original_parse_base


class TestEdgeCases(unittest.TestCase):
    """Test edge cases and complex scenarios"""
    
    def test_nested_optional_types(self):
        """Test nested Optional types (should be flattened)"""
        # Optional[Optional[str]] should be treated as Optional[str]
        nested_optional = Optional[Optional[str]]
        django_field, is_optional, related_model = parse_type_hint(nested_optional, 'test_field')
        self.assertEqual(django_field, models.CharField)
        self.assertTrue(is_optional)
        self.assertIsNone(related_model)
    
    def test_empty_list_type(self):
        """Test List without type parameter"""
        # This should trigger an error in get_list_inner_type
        with self.assertRaises(UnsupportedTypeError):
            parse_type_hint(list, 'test_field')  # Plain list, not List[Type]
    
    def test_all_type_mapping_coverage(self):
        """Ensure all types in TYPE_MAPPING are tested"""
        tested_types = {
            str, int, float, bool, datetime.datetime, datetime.date, 
            datetime.time, uuid.UUID, decimal.Decimal, dict, bytes
        }
        
        mapping_types = set(TYPE_MAPPING.keys())
        self.assertEqual(tested_types, mapping_types, 
                        f"Missing tests for types: {mapping_types - tested_types}")


def run_all_tests():
    """Run all type parser unit tests"""
    print("Running Type Parser Unit Tests")
    print("=" * 50)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    test_classes = [
        TestBasicTypeMappings,
        TestOptionalTypeHandling,
        TestRelationshipTypeDetection,
        TestErrorCases,
        TestEdgeCases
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
        print("✅ All type parser unit tests passed!")
        return True
    else:
        print(f"❌ {len(result.failures)} test(s) failed, {len(result.errors)} error(s)")
        return False


if __name__ == "__main__":
    run_all_tests()