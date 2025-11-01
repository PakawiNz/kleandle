#!/usr/bin/env python3
"""
Unit tests for error handling and edge cases.

Tests all custom exception types and messages, verifies error context
(field names, class names), tests unsupported type scenarios, and
tests invalid field attribute combinations.
"""

import datetime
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

from django_type_wrapper import DjangoTypeWrapper
from django_type_wrapper.fields import F, DESC, PK, INDEX, MAX_LENGTH, DEFAULT, UNIQUE, ON_DELETE, RELATED_NAME, VALIDATOR
from django_type_wrapper.exceptions import (
    UnsupportedTypeError, InvalidFieldAttributeError, 
    ModelGenerationError, ModelReferenceError
)


class TestUnsupportedTypeError(unittest.TestCase):
    """Test UnsupportedTypeError exception"""
    
    def test_unsupported_type_basic(self):
        """Test basic unsupported type error"""
        with self.assertRaises(UnsupportedTypeError) as context:
            class BadWrapper(DjangoTypeWrapper):
                id: int = F(PK)
                bad_field: complex  # Unsupported type
        
        error = context.exception
        self.assertIsInstance(error, UnsupportedTypeError)
        self.assertIn("Unsupported type hint", str(error))
        self.assertIn("complex", str(error))
    
    def test_unsupported_type_with_field_context(self):
        """Test unsupported type error includes field name"""
        with self.assertRaises(UnsupportedTypeError) as context:
            class BadWrapper(DjangoTypeWrapper):
                id: int = F(PK)
                problematic_field: frozenset  # Unsupported type
        
        error = context.exception
        self.assertEqual(error.field_name, 'problematic_field')
        self.assertIn("Field: problematic_field", str(error))
    
    def test_unsupported_type_with_class_context(self):
        """Test unsupported type error includes wrapper class name"""
        with self.assertRaises(UnsupportedTypeError) as context:
            class ProblematicWrapper(DjangoTypeWrapper):
                id: int = F(PK)
                bad_field: set  # Unsupported type
        
        error = context.exception
        self.assertEqual(error.wrapper_class, 'ProblematicWrapper')
        self.assertIn("Class: ProblematicWrapper", str(error))
    
    def test_unsupported_type_with_suggestions(self):
        """Test unsupported type error includes supported types"""
        with self.assertRaises(UnsupportedTypeError) as context:
            class BadWrapper(DjangoTypeWrapper):
                id: int = F(PK)
                bad_field: tuple  # Unsupported type
        
        error_message = str(context.exception)
        self.assertIn("Supported types:", error_message)
        self.assertIn("str", error_message)
        self.assertIn("int", error_message)
        self.assertIn("bool", error_message)
    
    def test_unsupported_list_inner_type(self):
        """Test error for List with unsupported inner type"""
        with self.assertRaises(UnsupportedTypeError) as context:
            class BadWrapper(DjangoTypeWrapper):
                id: int = F(PK)
                bad_list: List[complex]  # List with unsupported inner type
        
        error = context.exception
        self.assertIn("List type must contain model class", str(error))
        self.assertIn("complex", str(error))
    
    def test_unsupported_list_basic_type(self):
        """Test error for List with basic type (not model)"""
        with self.assertRaises(UnsupportedTypeError) as context:
            class BadWrapper(DjangoTypeWrapper):
                id: int = F(PK)
                string_list: List[str]  # List should contain model classes
        
        error_message = str(context.exception)
        self.assertIn("List type must contain model class", error_message)
        self.assertIn("str", error_message)
    
    def test_optional_unsupported_type(self):
        """Test error for Optional with unsupported type"""
        with self.assertRaises(UnsupportedTypeError) as context:
            class BadWrapper(DjangoTypeWrapper):
                id: int = F(PK)
                optional_bad: Optional[complex]  # Optional unsupported type
        
        error = context.exception
        self.assertIn("Unsupported type hint", str(error))
        self.assertIn("complex", str(error))


class TestInvalidFieldAttributeError(unittest.TestCase):
    """Test InvalidFieldAttributeError exception"""
    
    def test_multiple_pk_attributes(self):
        """Test error for multiple PK attributes"""
        with self.assertRaises(InvalidFieldAttributeError) as context:
            class BadWrapper(DjangoTypeWrapper):
                id: int = F(PK, PK)  # Multiple PK attributes
        
        error = context.exception
        self.assertIsInstance(error, InvalidFieldAttributeError)
        self.assertIn("Multiple __PK attributes specified", str(error))
        self.assertIsNotNone(error.conflicting_attributes)
        self.assertEqual(len(error.conflicting_attributes), 2)
    

    
    def test_multiple_desc_attributes(self):
        """Test error for multiple DESC attributes"""
        with self.assertRaises(InvalidFieldAttributeError) as context:
            class BadWrapper(DjangoTypeWrapper):
                name: str = F(DESC("First"), DESC("Second"))  # Multiple descriptions
        
        error = context.exception
        self.assertIn("Multiple DESC attributes specified", str(error))
    
    def test_multiple_max_length_attributes(self):
        """Test error for multiple MAX_LENGTH attributes"""
        with self.assertRaises(InvalidFieldAttributeError) as context:
            class BadWrapper(DjangoTypeWrapper):
                name: str = F(MAX_LENGTH(50), MAX_LENGTH(100))  # Multiple max lengths
        
        error = context.exception
        self.assertIn("Multiple MAX_LENGTH attributes specified", str(error))
    
    def test_multiple_individual_unique_attributes(self):
        """Test error for multiple individual UNIQUE attributes"""
        with self.assertRaises(InvalidFieldAttributeError) as context:
            class BadWrapper(DjangoTypeWrapper):
                name: str = F(UNIQUE(), UNIQUE())  # Multiple individual unique
        
        error = context.exception
        self.assertIn("Multiple individual UNIQUE attributes specified", str(error))
    
    def test_individual_and_group_unique_conflict(self):
        """Test error for mixing individual and group UNIQUE"""
        with self.assertRaises(InvalidFieldAttributeError) as context:
            class BadWrapper(DjangoTypeWrapper):
                name: str = F(UNIQUE(), UNIQUE("group1"))  # Individual + group unique
        
        error = context.exception
        self.assertIn("Cannot combine individual UNIQUE with group UNIQUE constraints", str(error))
    
    def test_multiple_group_unique_different_groups(self):
        """Test error for UNIQUE with different group names"""
        with self.assertRaises(InvalidFieldAttributeError) as context:
            class BadWrapper(DjangoTypeWrapper):
                name: str = F(UNIQUE("group1"), UNIQUE("group2"))  # Different groups
        
        error = context.exception
        self.assertIn("Multiple different group names specified", str(error))
    
    def test_duplicate_validator_functions(self):
        """Test error for duplicate validator functions"""
        def test_validator(value):
            pass
        
        with self.assertRaises(InvalidFieldAttributeError) as context:
            class BadWrapper(DjangoTypeWrapper):
                name: str = F(VALIDATOR(test_validator), VALIDATOR(test_validator))  # Duplicate validators
        
        error = context.exception
        self.assertIn("Duplicate validator functions specified", str(error))
    
    def test_max_length_with_wrong_field_type(self):
        """Test error for MAX_LENGTH with incompatible field type"""
        class BadWrapper(DjangoTypeWrapper):
            id: int = F(PK)
            number: int = F(MAX_LENGTH(50))  # MAX_LENGTH on IntegerField
        
        with self.assertRaises(InvalidFieldAttributeError) as context:
            # Error occurs during field creation
            BadWrapper(table='test.BadWrapper')
        
        error = context.exception
        self.assertIn("MAX_LENGTH attribute can only be used with text-based fields", str(error))
    
    def test_on_delete_with_wrong_field_type(self):
        """Test error for ON_DELETE with non-ForeignKey field"""
        class BadWrapper(DjangoTypeWrapper):
            id: int = F(PK)
            name: str = F(ON_DELETE(models.CASCADE))  # ON_DELETE on CharField
        
        with self.assertRaises(InvalidFieldAttributeError) as context:
            # Error occurs during field creation
            BadWrapper(table='test.BadWrapper')
        
        error = context.exception
        self.assertIn("ON_DELETE attribute can only be used with ForeignKey fields", str(error))
    
    def test_related_name_with_wrong_field_type(self):
        """Test error for RELATED_NAME with non-relationship field"""
        class BadWrapper(DjangoTypeWrapper):
            id: int = F(PK)
            name: str = F(RELATED_NAME("test_related"))  # RELATED_NAME on CharField
        
        with self.assertRaises(InvalidFieldAttributeError) as context:
            # Error occurs during field creation
            BadWrapper(table='test.BadWrapper')
        
        error = context.exception
        self.assertIn("RELATED_NAME attribute can only be used with ForeignKey or ManyToManyField", str(error))
    
    def test_error_context_information(self):
        """Test that errors include proper context information"""
        with self.assertRaises(InvalidFieldAttributeError) as context:
            class BadWrapper(DjangoTypeWrapper):
                problematic_field: str = F(DESC("First"), DESC("Second"))
        
        error = context.exception
        self.assertIsNotNone(error.conflicting_attributes)
        self.assertEqual(len(error.conflicting_attributes), 2)
        
        # Check error message formatting
        error_message = str(error)
        self.assertIn("Multiple DESC attributes specified", error_message)
        self.assertIn("Conflicting attributes:", error_message)


class TestModelGenerationError(unittest.TestCase):
    """Test ModelGenerationError exception"""
    
    def test_invalid_table_format_no_dot(self):
        """Test error for table name without dot"""
        with self.assertRaises(ModelGenerationError) as context:
            class BadWrapper(DjangoTypeWrapper, table='InvalidFormat'):
                id: int = F(PK)
        
        error = context.exception
        self.assertIsInstance(error, ModelGenerationError)
        self.assertIn("Invalid table format", str(error))
        self.assertIn("Expected 'app.ModelName'", str(error))
    
    def test_invalid_table_format_empty_app(self):
        """Test error for table name with empty app name"""
        with self.assertRaises(ModelGenerationError) as context:
            class BadWrapper(DjangoTypeWrapper, table='.ModelName'):
                id: int = F(PK)
        
        error = context.exception
        self.assertIn("Invalid table format", str(error))
    
    def test_invalid_table_format_empty_model(self):
        """Test error for table name with empty model name"""
        with self.assertRaises(ModelGenerationError) as context:
            class BadWrapper(DjangoTypeWrapper, table='app.'):
                id: int = F(PK)
        
        error = context.exception
        self.assertIn("Invalid table format", str(error))
    
    def test_invalid_table_format_too_many_dots(self):
        """Test error for table name with too many dots"""
        with self.assertRaises(ModelGenerationError) as context:
            class BadWrapper(DjangoTypeWrapper, table='app.model.extra'):
                id: int = F(PK)
        
        error = context.exception
        self.assertIn("Invalid table format", str(error))
    
    def test_model_generation_error_with_context(self):
        """Test ModelGenerationError includes wrapper class and table context"""
        with self.assertRaises(ModelGenerationError) as context:
            class ProblematicWrapper(DjangoTypeWrapper, table='InvalidFormat'):
                id: int = F(PK)
        
        error = context.exception
        self.assertEqual(error.wrapper_class, 'ProblematicWrapper')
        self.assertEqual(error.table, 'InvalidFormat')
        self.assertIn("Wrapper class: ProblematicWrapper", str(error))
        self.assertIn("Table: InvalidFormat", str(error))
    
    def test_no_django_model_error(self):
        """Test error when accessing Django model that doesn't exist"""
        class WrapperWithoutTable(DjangoTypeWrapper):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
        
        with self.assertRaises(ModelGenerationError) as context:
            WrapperWithoutTable.get_django_model()
        
        error = context.exception
        self.assertIn("No Django model generated", str(error))
        self.assertIn("table parameter", str(error))
        self.assertEqual(error.wrapper_class, 'WrapperWithoutTable')


class TestModelReferenceError(unittest.TestCase):
    """Test ModelReferenceError exception"""
    
    def test_model_reference_error_basic(self):
        """Test basic ModelReferenceError"""
        error = ModelReferenceError("Cannot resolve model reference")
        self.assertIsInstance(error, ModelReferenceError)
        self.assertIn("Cannot resolve model reference", str(error))
    
    def test_model_reference_error_with_model_name(self):
        """Test ModelReferenceError with referenced model name"""
        error = ModelReferenceError(
            "Cannot resolve model reference",
            referenced_model="UnknownModel"
        )
        
        self.assertEqual(error.referenced_model, "UnknownModel")
        self.assertIn("Referenced model: UnknownModel", str(error))
    
    def test_model_reference_error_with_suggestions(self):
        """Test ModelReferenceError with suggestions"""
        error = ModelReferenceError(
            "Cannot resolve model reference",
            referenced_model="UnknownModel",
            suggestions=["KnownModel", "SimilarModel"]
        )
        
        self.assertEqual(error.suggestions, ["KnownModel", "SimilarModel"])
        self.assertIn("Suggestions: KnownModel, SimilarModel", str(error))
    
    def test_model_reference_error_formatting(self):
        """Test ModelReferenceError message formatting"""
        error = ModelReferenceError(
            "Model not found",
            referenced_model="MissingModel",
            suggestions=["ExistingModel"]
        )
        
        error_message = str(error)
        self.assertIn("Model not found", error_message)
        self.assertIn("Referenced model: MissingModel", error_message)
        self.assertIn("Suggestions: ExistingModel", error_message)


class TestEdgeCases(unittest.TestCase):
    """Test various edge cases and unusual scenarios"""
    
    def test_empty_wrapper_class(self):
        """Test wrapper class with no fields"""
        class EmptyWrapper(DjangoTypeWrapper):
            pass
        
        # Should not raise an error
        self.assertEqual(len(EmptyWrapper._field_definitions), 0)
        self.assertIsNone(EmptyWrapper._django_model)
    
    def test_wrapper_class_with_only_private_attributes(self):
        """Test wrapper class with only private attributes"""
        class PrivateOnlyWrapper(DjangoTypeWrapper):
            _private_field: str = "should be ignored"
            __dunder_field: int = 42
        
        # Private attributes should be ignored
        self.assertEqual(len(PrivateOnlyWrapper._field_definitions), 0)
    
    def test_nested_optional_types(self):
        """Test nested Optional types"""
        class NestedOptionalWrapper(DjangoTypeWrapper):
            id: int = F(PK)
            # Optional[Optional[str]] should be flattened to Optional[str]
            nested_optional: Optional[Optional[str]] = F(MAX_LENGTH(100))
        
        field_def = NestedOptionalWrapper._field_definitions['nested_optional']
        self.assertTrue(field_def.is_optional)
        self.assertEqual(field_def.django_field_class, models.CharField)
    
    def test_union_with_multiple_non_none_types(self):
        """Test Union with multiple non-None types (not Optional)"""
        with self.assertRaises(UnsupportedTypeError):
            class BadUnionWrapper(DjangoTypeWrapper):
                id: int = F(PK)
                # Union[str, int] is not supported (not Optional)
                union_field: Union[str, int]
    
    def test_field_descriptor_without_attributes(self):
        """Test field with F() but no attributes"""
        class MinimalWrapper(DjangoTypeWrapper):
            id: int = F(PK)
            name: str = F()  # F() with no attributes
        
        field_def = MinimalWrapper._field_definitions['name']
        self.assertIsNotNone(field_def.field_descriptor)
        self.assertEqual(len(field_def.field_descriptor.attributes), 0)
    
    def test_field_without_descriptor(self):
        """Test field without F() descriptor"""
        class NoDescriptorWrapper(DjangoTypeWrapper):
            id: int = F(PK)
            name: str  # No F() descriptor
        
        field_def = NoDescriptorWrapper._field_definitions['name']
        self.assertIsNone(field_def.field_descriptor)
        self.assertEqual(field_def.django_field_class, models.CharField)
    
    def test_serialization_with_missing_attributes(self):
        """Test serialization when instance has missing attributes"""
        class TestWrapper(DjangoTypeWrapper):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
            age: int
        
        instance = TestWrapper()
        # Don't set any attributes
        
        result = instance.to_dict()
        
        # Should handle missing attributes gracefully
        self.assertIsInstance(result, dict)
    
    def test_deserialization_with_type_conversion_errors(self):
        """Test deserialization with type conversion errors"""
        class TestWrapper(DjangoTypeWrapper):
            id: int = F(PK)
            age: int
        
        # Try to deserialize invalid data
        with self.assertRaises(ValueError):
            TestWrapper.from_dict({
                'id': 1,
                'age': 'not_a_number'  # Should cause conversion error
            })
    
    def test_circular_relationship_references(self):
        """Test handling of circular relationship references"""
        # This tests ForwardRef handling
        class SelfReferencingWrapper(DjangoTypeWrapper):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
            parent: Optional['SelfReferencingWrapper'] = F(ON_DELETE(models.CASCADE))
        
        # Should not raise an error during class creation
        field_def = SelfReferencingWrapper._field_definitions['parent']
        self.assertTrue(field_def.is_relationship)
        self.assertTrue(field_def.is_optional)
    
    def test_inheritance_with_conflicting_field_names(self):
        """Test inheritance where child overrides parent field with different type"""
        class Parent(DjangoTypeWrapper):
            id: int = F(PK)
            value: str = F(MAX_LENGTH(50))
        
        class Child(Parent):
            value: int = F(DEFAULT(0))  # Override with different type
        
        # Child should have the overridden field definition
        field_def = Child._field_definitions['value']
        self.assertEqual(field_def.python_type, int)
        self.assertEqual(field_def.django_field_class, models.IntegerField)
    
    def test_multiple_inheritance_with_field_conflicts(self):
        """Test multiple inheritance with field name conflicts"""
        class Mixin1(DjangoTypeWrapper):
            name: str = F(MAX_LENGTH(50))
        
        class Mixin2(DjangoTypeWrapper):
            name: str = F(MAX_LENGTH(100))  # Different max_length
        
        class Child(Mixin1, Mixin2):
            id: int = F(PK)
        
        # Should use the first mixin's definition (MRO order)
        field_def = Child._field_definitions['name']
        self.assertEqual(field_def.python_type, str)
    
    def test_wrapper_class_as_base_class(self):
        """Test using wrapper class as base for regular Python class"""
        class WrapperBase(DjangoTypeWrapper):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
        
        class RegularChild(WrapperBase):
            # Regular Python class inheriting from wrapper
            def some_method(self):
                return "test"
        
        # Should still have wrapper functionality
        self.assertIn('id', RegularChild._field_definitions)
        self.assertIn('name', RegularChild._field_definitions)
        
        # Should be able to create instances
        instance = RegularChild(id=1, name="test")
        self.assertEqual(instance.id, 1)
        self.assertEqual(instance.some_method(), "test")


class TestErrorMessageQuality(unittest.TestCase):
    """Test quality and helpfulness of error messages"""
    
    def test_error_messages_are_descriptive(self):
        """Test that error messages provide clear information"""
        with self.assertRaises(UnsupportedTypeError) as context:
            class BadWrapper(DjangoTypeWrapper):
                bad_field: complex
        
        error_message = str(context.exception)
        
        # Should mention the problematic type
        self.assertIn("complex", error_message)
        
        # Should provide helpful information
        self.assertIn("Unsupported type hint", error_message)
        self.assertIn("Supported types:", error_message)
    
    def test_error_messages_include_context(self):
        """Test that error messages include relevant context"""
        with self.assertRaises(InvalidFieldAttributeError) as context:
            class ProblematicClass(DjangoTypeWrapper):
                problematic_field: str = F(PK, PK)
        
        error_message = str(context.exception)
        
        # Should include information about what went wrong
        self.assertIn("Multiple", error_message)
        self.assertIn("PK", error_message)
        self.assertIn("Conflicting attributes:", error_message)
    
    def test_error_messages_suggest_solutions(self):
        """Test that error messages suggest solutions where possible"""
        with self.assertRaises(UnsupportedTypeError) as context:
            class BadWrapper(DjangoTypeWrapper):
                bad_list: List[str]  # Should suggest using model classes
        
        error_message = str(context.exception)
        
        # Should suggest what to do instead
        self.assertIn("List type must contain model class", error_message)
    
    def test_field_validation_error_context(self):
        """Test that field validation errors include field context"""
        def strict_validator(value):
            if not value or len(value) < 5:
                raise ValueError("Value must be at least 5 characters")
        
        class StrictWrapper(DjangoTypeWrapper):
            id: int = F(PK)
            name: str = F(VALIDATOR(strict_validator))
        
        with self.assertRaises(ValueError) as context:
            StrictWrapper.from_dict({'id': 1, 'name': 'abc'})  # Too short
        
        error_message = str(context.exception)
        self.assertIn("Validation failed for field 'name'", error_message)
        self.assertIn("Value must be at least 5 characters", error_message)


def run_all_tests():
    """Run all error handling and edge case tests"""
    print("Running Error Handling and Edge Case Tests")
    print("=" * 50)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    test_classes = [
        TestUnsupportedTypeError,
        TestInvalidFieldAttributeError,
        TestModelGenerationError,
        TestModelReferenceError,
        TestEdgeCases,
        TestErrorMessageQuality,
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
        print("✅ All error handling and edge case tests passed!")
        return True
    else:
        print(f"❌ {len(result.failures)} test(s) failed, {len(result.errors)} error(s)")
        return False


if __name__ == "__main__":
    run_all_tests()