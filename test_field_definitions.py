#!/usr/bin/env python3
"""
Unit tests for field definition system.

Tests FieldDefinition creation from type hints, Django field generation,
optional field handling, and relationship field creation.
"""

import datetime
import decimal
import uuid
import unittest
from typing import Optional, List, Union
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

from django_type_wrapper.field_definition import FieldDefinition
from django_type_wrapper.fields import F, DESC, PK, INDEX, MAX_LENGTH, DEFAULT, NULL, BLANK, UNIQUE, ON_DELETE, RELATED_NAME, VALIDATOR
from django_type_wrapper.exceptions import UnsupportedTypeError


class TestFieldDefinitionCreation(unittest.TestCase):
    """Test FieldDefinition creation from type hints"""
    
    def test_basic_type_field_definition(self):
        """Test field definition creation for basic types"""
        test_cases = [
            (str, models.CharField),
            (int, models.IntegerField),
            (float, models.FloatField),
            (bool, models.BooleanField),
            (datetime.datetime, models.DateTimeField),
            (datetime.date, models.DateField),
            (datetime.time, models.TimeField),
            (uuid.UUID, models.UUIDField),
            (decimal.Decimal, models.DecimalField),
            (dict, models.JSONField),
            (bytes, models.BinaryField),
        ]
        
        for python_type, expected_django_field in test_cases:
            with self.subTest(python_type=python_type):
                field_def = FieldDefinition("test_field", python_type)
                
                self.assertEqual(field_def.name, "test_field")
                self.assertEqual(field_def.python_type, python_type)
                self.assertEqual(field_def.django_field_class, expected_django_field)
                self.assertFalse(field_def.is_optional)
                self.assertFalse(field_def.is_relationship)
                self.assertIsNone(field_def.related_model)
    
    def test_optional_type_field_definition(self):
        """Test field definition creation for Optional types"""
        test_cases = [
            Optional[str],
            Optional[int],
            Optional[datetime.datetime],
            Union[str, None],
            Union[None, int],
        ]
        
        for optional_type in test_cases:
            with self.subTest(optional_type=optional_type):
                field_def = FieldDefinition("test_field", optional_type)
                
                self.assertTrue(field_def.is_optional)
                self.assertFalse(field_def.is_relationship)
    
    def test_field_definition_with_descriptor(self):
        """Test field definition creation with field descriptor"""
        descriptor = F(DESC("Test field"), INDEX, MAX_LENGTH(100))
        field_def = FieldDefinition("test_field", str, descriptor)
        
        self.assertEqual(field_def.name, "test_field")
        self.assertEqual(field_def.python_type, str)
        self.assertEqual(field_def.django_field_class, models.CharField)
        self.assertIs(field_def.field_descriptor, descriptor)
    
    def test_field_definition_without_descriptor(self):
        """Test field definition creation without field descriptor"""
        field_def = FieldDefinition("test_field", str)
        
        self.assertIsNone(field_def.field_descriptor)
    
    def test_unsupported_type_error(self):
        """Test that unsupported types raise UnsupportedTypeError"""
        with self.assertRaises(UnsupportedTypeError) as context:
            FieldDefinition("test_field", complex)
        
        error = context.exception
        self.assertEqual(error.field_name, "test_field")
        self.assertIn("Unsupported type hint", str(error))
    
    def test_field_definition_string_representation(self):
        """Test FieldDefinition string representation"""
        field_def = FieldDefinition("test_field", str)
        repr_str = repr(field_def)
        
        self.assertIn("FieldDefinition", repr_str)
        self.assertIn("name='test_field'", repr_str)
        self.assertIn("python_type=<class 'str'>", repr_str)
        self.assertIn("django_field=CharField", repr_str)
        self.assertIn("optional=False", repr_str)
        self.assertIn("relationship=False", repr_str)


class TestRelationshipFieldDefinitions(unittest.TestCase):
    """Test field definitions for relationship fields"""
    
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
            _table_name = 'test.TestWrapper'
            
            @classmethod
            def get_django_model(cls):
                return TestModel
        
        self.TestWrapper = TestWrapper
    
    def test_foreign_key_field_definition(self):
        """Test field definition for foreign key relationships"""
        field_def = FieldDefinition("test_field", self.TestModel)
        
        self.assertEqual(field_def.django_field_class, models.ForeignKey)
        self.assertTrue(field_def.is_relationship)
        self.assertEqual(field_def.related_model, self.TestModel)
        self.assertFalse(field_def.is_optional)
    
    def test_optional_foreign_key_field_definition(self):
        """Test field definition for optional foreign key relationships"""
        field_def = FieldDefinition("test_field", Optional[self.TestModel])
        
        self.assertEqual(field_def.django_field_class, models.ForeignKey)
        self.assertTrue(field_def.is_relationship)
        self.assertEqual(field_def.related_model, self.TestModel)
        self.assertTrue(field_def.is_optional)
    
    def test_many_to_many_field_definition(self):
        """Test field definition for many-to-many relationships"""
        field_def = FieldDefinition("test_field", List[self.TestModel])
        
        self.assertEqual(field_def.django_field_class, models.ManyToManyField)
        self.assertTrue(field_def.is_relationship)
        self.assertEqual(field_def.related_model, self.TestModel)
        self.assertFalse(field_def.is_optional)
    
    def test_wrapper_class_relationship(self):
        """Test field definition with wrapper class relationship"""
        field_def = FieldDefinition("test_field", self.TestWrapper)
        
        self.assertEqual(field_def.django_field_class, models.ForeignKey)
        self.assertTrue(field_def.is_relationship)
        self.assertEqual(field_def.related_model, self.TestWrapper)
    
    def test_string_reference_relationship(self):
        """Test field definition with string reference (ForwardRef)"""
        from typing import ForwardRef
        forward_ref = ForwardRef('TestModel')
        
        field_def = FieldDefinition("test_field", forward_ref)
        
        self.assertEqual(field_def.django_field_class, models.ForeignKey)
        self.assertTrue(field_def.is_relationship)
        self.assertEqual(field_def.related_model, 'TestModel')


class TestDjangoFieldGeneration(unittest.TestCase):
    """Test Django field generation from field definitions"""
    
    def test_basic_field_generation(self):
        """Test basic Django field generation"""
        field_def = FieldDefinition("test_field", str)
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.CharField)
        self.assertEqual(django_field.max_length, 255)  # Default max_length
        self.assertFalse(django_field.null)
        self.assertFalse(django_field.blank)
    
    def test_optional_field_generation(self):
        """Test optional field generation with null/blank"""
        field_def = FieldDefinition("test_field", Optional[str])
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.CharField)
        self.assertTrue(django_field.null)
        self.assertTrue(django_field.blank)
    
    def test_field_with_attributes_generation(self):
        """Test field generation with attributes"""
        descriptor = F(DESC("Test field"), INDEX, MAX_LENGTH(100), DEFAULT("default"))
        field_def = FieldDefinition("test_field", str, descriptor)
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.CharField)
        self.assertEqual(django_field.help_text, "Test field")
        self.assertTrue(django_field.db_index)
        self.assertEqual(django_field.max_length, 100)
        self.assertEqual(django_field.default, "default")
    
    def test_primary_key_field_generation(self):
        """Test primary key field generation"""
        descriptor = F(PK)
        field_def = FieldDefinition("id", int, descriptor)
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.IntegerField)
        self.assertTrue(django_field.primary_key)
    
    def test_unique_field_generation(self):
        """Test unique field generation"""
        descriptor = F(UNIQUE())
        field_def = FieldDefinition("test_field", str, descriptor)
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.CharField)
        self.assertTrue(django_field.unique)
    
    def test_integer_field_generation(self):
        """Test integer field generation"""
        field_def = FieldDefinition("test_field", int)
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.IntegerField)
        self.assertFalse(django_field.null)
    
    def test_datetime_field_generation(self):
        """Test datetime field generation"""
        field_def = FieldDefinition("test_field", datetime.datetime)
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.DateTimeField)
    
    def test_uuid_field_generation(self):
        """Test UUID field generation"""
        field_def = FieldDefinition("test_field", uuid.UUID)
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.UUIDField)
    
    def test_json_field_generation(self):
        """Test JSON field generation"""
        field_def = FieldDefinition("test_field", dict)
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.JSONField)


class TestRelationshipFieldGeneration(unittest.TestCase):
    """Test Django field generation for relationships"""
    
    def setUp(self):
        """Set up test model classes"""
        class TestModel(models.Model):
            name = models.CharField(max_length=50)
            
            class Meta:
                app_label = 'test'
        
        self.TestModel = TestModel
    
    def test_foreign_key_field_generation(self):
        """Test foreign key field generation"""
        field_def = FieldDefinition("test_field", self.TestModel)
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.ForeignKey)
        self.assertEqual(django_field.related_model, self.TestModel)
        self.assertEqual(django_field.on_delete, models.CASCADE)  # Default for required FK
        self.assertFalse(django_field.null)
    
    def test_optional_foreign_key_field_generation(self):
        """Test optional foreign key field generation"""
        field_def = FieldDefinition("test_field", Optional[self.TestModel])
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.ForeignKey)
        self.assertEqual(django_field.related_model, self.TestModel)
        self.assertEqual(django_field.on_delete, models.SET_NULL)  # Default for optional FK
        self.assertTrue(django_field.null)
        self.assertTrue(django_field.blank)
    
    def test_foreign_key_with_on_delete_attribute(self):
        """Test foreign key with explicit ON_DELETE attribute"""
        descriptor = F(ON_DELETE(models.PROTECT))
        field_def = FieldDefinition("test_field", self.TestModel, descriptor)
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.ForeignKey)
        self.assertEqual(django_field.on_delete, models.PROTECT)
    
    def test_foreign_key_with_related_name(self):
        """Test foreign key with RELATED_NAME attribute"""
        descriptor = F(RELATED_NAME("test_related"))
        field_def = FieldDefinition("test_field", self.TestModel, descriptor)
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.ForeignKey)
        self.assertEqual(django_field.related_name, "test_related")
    
    def test_many_to_many_field_generation(self):
        """Test many-to-many field generation"""
        field_def = FieldDefinition("test_field", List[self.TestModel])
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.ManyToManyField)
        self.assertEqual(django_field.related_model, self.TestModel)
    
    def test_many_to_many_with_related_name(self):
        """Test many-to-many with RELATED_NAME attribute"""
        descriptor = F(RELATED_NAME("test_related"))
        field_def = FieldDefinition("test_field", List[self.TestModel], descriptor)
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.ManyToManyField)
        self.assertEqual(django_field.related_name, "test_related")
    
    def test_string_reference_field_generation(self):
        """Test field generation with string reference"""
        from typing import ForwardRef
        forward_ref = ForwardRef('TestModel')
        
        field_def = FieldDefinition("test_field", forward_ref)
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.ForeignKey)
        self.assertEqual(django_field.remote_field.model, 'TestModel')


class TestFieldDefinitionEdgeCases(unittest.TestCase):
    """Test edge cases and error conditions"""
    
    def test_char_field_without_max_length_gets_default(self):
        """Test that CharField gets default max_length if not specified"""
        field_def = FieldDefinition("test_field", str)
        django_field = field_def.create_django_field()
        
        self.assertEqual(django_field.max_length, 255)
    
    def test_char_field_with_explicit_max_length(self):
        """Test that explicit MAX_LENGTH overrides default"""
        descriptor = F(MAX_LENGTH(100))
        field_def = FieldDefinition("test_field", str, descriptor)
        django_field = field_def.create_django_field()
        
        self.assertEqual(django_field.max_length, 100)
    
    def test_field_with_multiple_attributes(self):
        """Test field with multiple attributes"""
        descriptor = F(
            DESC("Complex field"),
            INDEX,
            MAX_LENGTH(200),
            DEFAULT("test"),
            NULL(True),
            BLANK(True)
        )
        field_def = FieldDefinition("test_field", str, descriptor)
        django_field = field_def.create_django_field()
        
        self.assertEqual(django_field.help_text, "Complex field")
        self.assertTrue(django_field.db_index)
        self.assertEqual(django_field.max_length, 200)
        self.assertEqual(django_field.default, "test")
        self.assertTrue(django_field.null)
        self.assertTrue(django_field.blank)
    
    def test_field_with_validator(self):
        """Test field with custom validator"""
        def test_validator(value):
            if len(value) < 3:
                raise ValueError("Value too short")
        
        descriptor = F(VALIDATOR(test_validator))
        field_def = FieldDefinition("test_field", str, descriptor)
        django_field = field_def.create_django_field()
        
        self.assertIn(test_validator, django_field.validators)
    
    def test_optional_field_sets_null_and_blank(self):
        """Test that optional type automatically sets null=True and blank=True"""
        field_def = FieldDefinition("test_field", Optional[str])
        django_field = field_def.create_django_field()
        
        # Optional type should automatically set null=True and blank=True
        self.assertTrue(django_field.null)
        self.assertTrue(django_field.blank)
    
    def test_non_optional_field_defaults(self):
        """Test that non-optional fields have null=False and blank=False by default"""
        field_def = FieldDefinition("test_field", str)
        django_field = field_def.create_django_field()
        
        # Non-optional fields should default to null=False, blank=False
        self.assertFalse(django_field.null)
        self.assertFalse(django_field.blank)


class TestWrapperClassRelationships(unittest.TestCase):
    """Test relationships with wrapper classes"""
    
    def setUp(self):
        """Set up mock wrapper classes"""
        class MockWrapperWithModel:
            _field_definitions = {}
            _table_name = 'test.MockModel'
            
            @classmethod
            def get_django_model(cls):
                class MockDjangoModel(models.Model):
                    name = models.CharField(max_length=50)
                    
                    class Meta:
                        app_label = 'test'
                
                return MockDjangoModel
        
        class MockWrapperWithoutModel:
            _field_definitions = {}
            _table_name = 'test.MockModel'
            
            @classmethod
            def get_django_model(cls):
                raise Exception("Model not generated yet")
        
        class MockWrapperNoTable:
            _field_definitions = {}
            
            @classmethod
            def get_django_model(cls):
                raise Exception("Model not generated yet")
        
        self.MockWrapperWithModel = MockWrapperWithModel
        self.MockWrapperWithoutModel = MockWrapperWithoutModel
        self.MockWrapperNoTable = MockWrapperNoTable
    
    def test_wrapper_class_with_django_model(self):
        """Test relationship with wrapper class that has Django model"""
        field_def = FieldDefinition("test_field", self.MockWrapperWithModel)
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.ForeignKey)
        # Should use the Django model from the wrapper
        expected_model = self.MockWrapperWithModel.get_django_model()
        self.assertEqual(django_field.related_model, expected_model)
    
    def test_wrapper_class_without_django_model_uses_table_name(self):
        """Test relationship with wrapper class that doesn't have Django model yet"""
        field_def = FieldDefinition("test_field", self.MockWrapperWithoutModel)
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.ForeignKey)
        # Should use string reference from table name
        self.assertEqual(django_field.remote_field.model, 'MockModel')
    
    def test_wrapper_class_without_table_uses_class_name(self):
        """Test relationship with wrapper class that has no table name"""
        field_def = FieldDefinition("test_field", self.MockWrapperNoTable)
        django_field = field_def.create_django_field()
        
        self.assertIsInstance(django_field, models.ForeignKey)
        # Should use class name as string reference
        self.assertEqual(django_field.remote_field.model, 'MockWrapperNoTable')


def run_all_tests():
    """Run all field definition unit tests"""
    print("Running Field Definition System Unit Tests")
    print("=" * 50)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    test_classes = [
        TestFieldDefinitionCreation,
        TestRelationshipFieldDefinitions,
        TestDjangoFieldGeneration,
        TestRelationshipFieldGeneration,
        TestFieldDefinitionEdgeCases,
        TestWrapperClassRelationships,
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
        print("✅ All field definition system unit tests passed!")
        return True
    else:
        print(f"❌ {len(result.failures)} test(s) failed, {len(result.errors)} error(s)")
        return False


if __name__ == "__main__":
    run_all_tests()