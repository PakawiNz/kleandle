#!/usr/bin/env python3
"""
Unit tests for field attribute system.

Tests F() function, FieldDescriptor, all attribute classes,
validation logic, and error handling.
"""

import unittest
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

from django_type_wrapper.fields import (
    F, FieldDescriptor, FieldAttribute, UniqueFieldAttribute,
    PK, INDEX, DESC, MAX_LENGTH, DEFAULT, UNIQUE,
    ON_DELETE, RELATED_NAME, VALIDATOR
)
from django_type_wrapper.exceptions import InvalidFieldAttributeError


class TestFFunction(unittest.TestCase):
    """Test F() function"""
    
    def test_f_function_returns_field_descriptor(self):
        """Test that F() returns a FieldDescriptor instance"""
        descriptor = F(PK, DESC("Test field"))
        self.assertIsInstance(descriptor, FieldDescriptor)
    
    def test_f_function_with_no_attributes(self):
        """Test F() with no attributes"""
        descriptor = F()
        self.assertIsInstance(descriptor, FieldDescriptor)
        self.assertEqual(len(descriptor.attributes), 0)
    
    def test_f_function_with_single_attribute(self):
        """Test F() with single attribute"""
        descriptor = F(PK)
        self.assertEqual(len(descriptor.attributes), 1)
        self.assertIs(descriptor.attributes[0], PK)
    
    def test_f_function_with_multiple_attributes(self):
        """Test F() with multiple attributes"""
        desc_attr = DESC("Test description")
        descriptor = F(PK, INDEX, desc_attr)
        self.assertEqual(len(descriptor.attributes), 3)
        self.assertIs(descriptor.attributes[0], PK)
        self.assertIs(descriptor.attributes[1], INDEX)
        self.assertIs(descriptor.attributes[2], desc_attr)


class TestFieldDescriptor(unittest.TestCase):
    """Test FieldDescriptor class"""
    
    def test_field_descriptor_creation(self):
        """Test FieldDescriptor creation with attributes"""
        attributes = (PK, INDEX, DESC("Test"))
        descriptor = FieldDescriptor(attributes)
        self.assertEqual(descriptor.attributes, attributes)
    
    def test_apply_to_field_basic(self):
        """Test applying attributes to Django field"""
        descriptor = F(DESC("Test field"), INDEX)
        field = descriptor.apply_to_field(models.CharField, max_length=50)
        
        self.assertIsInstance(field, models.CharField)
        self.assertEqual(field.help_text, "Test field")
        self.assertTrue(field.db_index)
        self.assertEqual(field.max_length, 50)
    
    def test_apply_to_field_with_pk(self):
        """Test applying PK attribute to field"""
        descriptor = F(PK)
        field = descriptor.apply_to_field(models.IntegerField)
        
        self.assertIsInstance(field, models.IntegerField)
        self.assertTrue(field.primary_key)
    
    def test_apply_to_field_with_defaults(self):
        """Test applying DEFAULT attribute to field"""
        descriptor = F(DEFAULT(42))
        field = descriptor.apply_to_field(models.IntegerField)
        
        self.assertIsInstance(field, models.IntegerField)
        self.assertEqual(field.default, 42)
    
    def test_validation_during_creation(self):
        """Test that validation occurs during FieldDescriptor creation"""
        # This should raise an error due to multiple PK attributes
        with self.assertRaises(InvalidFieldAttributeError):
            F(PK, PK)


class TestSingletonAttributes(unittest.TestCase):
    """Test singleton attributes (PK, INDEX)"""
    
    def test_pk_attribute(self):
        """Test PK attribute"""
        field_kwargs = {}
        PK.apply(field_kwargs)
        self.assertEqual(field_kwargs, {'primary_key': True})
    
    def test_pk_string_representation(self):
        """Test PK string representation"""
        self.assertEqual(str(PK), "PK")
    
    def test_index_attribute(self):
        """Test INDEX attribute"""
        field_kwargs = {}
        INDEX.apply(field_kwargs)
        self.assertEqual(field_kwargs, {'db_index': True})
    
    def test_index_string_representation(self):
        """Test INDEX string representation"""
        self.assertEqual(str(INDEX), "INDEX")
    
    def test_pk_singleton_behavior(self):
        """Test that PK is a singleton"""
        from django_type_wrapper.fields import PK as PK2
        self.assertIs(PK, PK2)
    
    def test_index_singleton_behavior(self):
        """Test that INDEX is a singleton"""
        from django_type_wrapper.fields import INDEX as INDEX2
        self.assertIs(INDEX, INDEX2)


class TestParameterizedAttributes(unittest.TestCase):
    """Test parameterized attributes (DESC, MAX_LENGTH, etc.)"""
    
    def test_desc_attribute(self):
        """Test DESC attribute"""
        desc = DESC("Test description")
        field_kwargs = {}
        desc.apply(field_kwargs)
        self.assertEqual(field_kwargs, {'help_text': "Test description"})
    
    def test_desc_string_representation(self):
        """Test DESC string representation"""
        desc = DESC("Test description")
        self.assertEqual(str(desc), "DESC('Test description')")
    
    def test_max_length_attribute(self):
        """Test MAX_LENGTH attribute"""
        max_len = MAX_LENGTH(100)
        field_kwargs = {}
        max_len.apply(field_kwargs)
        self.assertEqual(field_kwargs, {'max_length': 100})
    
    def test_max_length_string_representation(self):
        """Test MAX_LENGTH string representation"""
        max_len = MAX_LENGTH(100)
        self.assertEqual(str(max_len), "MAX_LENGTH(100)")
    
    def test_default_attribute(self):
        """Test DEFAULT attribute"""
        default = DEFAULT("test_value")
        field_kwargs = {}
        default.apply(field_kwargs)
        self.assertEqual(field_kwargs, {'default': "test_value"})
    
    def test_default_string_representation(self):
        """Test DEFAULT string representation"""
        default = DEFAULT("test_value")
        self.assertEqual(str(default), "DEFAULT(test_value)")
    



class TestUniqueAttribute(unittest.TestCase):
    """Test UNIQUE attribute with group functionality"""
    
    def test_unique_individual(self):
        """Test individual UNIQUE constraint"""
        unique_attr = UNIQUE()
        field_kwargs = {}
        unique_attr.apply(field_kwargs)
        self.assertEqual(field_kwargs, {'unique': True})
    
    def test_unique_with_group(self):
        """Test UNIQUE with group name"""
        unique_attr = UNIQUE("test_group")
        field_kwargs = {}
        unique_attr.apply(field_kwargs)
        # Should not set unique=True when group_name is specified
        self.assertEqual(field_kwargs, {})
    
    def test_unique_string_representation(self):
        """Test UNIQUE string representation"""
        unique_individual = UNIQUE()
        self.assertEqual(str(unique_individual), "UNIQUE()")
        
        unique_group = UNIQUE("test_group")
        self.assertEqual(str(unique_group), "UNIQUE(group_name='test_group')")
    
    def test_unique_group_name_property(self):
        """Test UNIQUE group_name property"""
        unique_individual = UNIQUE()
        self.assertIsNone(unique_individual.group_name)
        
        unique_group = UNIQUE("test_group")
        self.assertEqual(unique_group.group_name, "test_group")


class TestRelationshipAttributes(unittest.TestCase):
    """Test relationship-specific attributes"""
    
    def test_on_delete_attribute(self):
        """Test ON_DELETE attribute"""
        on_delete_attr = ON_DELETE(models.CASCADE)
        field_kwargs = {}
        on_delete_attr.apply(field_kwargs)
        self.assertEqual(field_kwargs, {'on_delete': models.CASCADE})
    
    def test_on_delete_string_representation(self):
        """Test ON_DELETE string representation"""
        on_delete_attr = ON_DELETE(models.CASCADE)
        self.assertEqual(str(on_delete_attr), f"ON_DELETE({models.CASCADE})")
    
    def test_related_name_attribute(self):
        """Test RELATED_NAME attribute"""
        related_name_attr = RELATED_NAME("test_related")
        field_kwargs = {}
        related_name_attr.apply(field_kwargs)
        self.assertEqual(field_kwargs, {'related_name': "test_related"})
    
    def test_related_name_string_representation(self):
        """Test RELATED_NAME string representation"""
        related_name_attr = RELATED_NAME("test_related")
        self.assertEqual(str(related_name_attr), "RELATED_NAME('test_related')")


class TestValidatorAttribute(unittest.TestCase):
    """Test VALIDATOR attribute"""
    
    def test_validator_attribute(self):
        """Test VALIDATOR attribute"""
        def test_validator(value):
            if value < 0:
                raise ValueError("Value must be positive")
        
        validator_attr = VALIDATOR(test_validator)
        field_kwargs = {}
        validator_attr.apply(field_kwargs)
        
        self.assertIn('validators', field_kwargs)
        self.assertEqual(len(field_kwargs['validators']), 1)
        self.assertIs(field_kwargs['validators'][0], test_validator)
    
    def test_validator_multiple_validators(self):
        """Test multiple VALIDATOR attributes"""
        def validator1(value):
            pass
        
        def validator2(value):
            pass
        
        descriptor = F(VALIDATOR(validator1), VALIDATOR(validator2))
        field_kwargs = {}
        
        # Apply validators
        for attr in descriptor.attributes:
            attr.apply(field_kwargs)
        
        self.assertIn('validators', field_kwargs)
        self.assertEqual(len(field_kwargs['validators']), 2)
        self.assertIn(validator1, field_kwargs['validators'])
        self.assertIn(validator2, field_kwargs['validators'])
    
    def test_validator_string_representation(self):
        """Test VALIDATOR string representation"""
        def test_validator(value):
            pass
        
        validator_attr = VALIDATOR(test_validator)
        self.assertEqual(str(validator_attr), "VALIDATOR(test_validator)")


class TestAttributeValidation(unittest.TestCase):
    """Test attribute validation logic"""
    
    def test_multiple_pk_validation(self):
        """Test validation prevents multiple PK attributes"""
        with self.assertRaises(InvalidFieldAttributeError) as context:
            F(PK, PK)
        
        error = context.exception
        self.assertIn("Multiple __PK attributes specified", str(error))
    

    
    def test_multiple_desc_validation(self):
        """Test validation prevents multiple DESC attributes"""
        with self.assertRaises(InvalidFieldAttributeError) as context:
            F(DESC("First"), DESC("Second"))
        
        error = context.exception
        self.assertIn("Multiple DESC attributes specified", str(error))
    
    def test_multiple_max_length_validation(self):
        """Test validation prevents multiple MAX_LENGTH attributes"""
        with self.assertRaises(InvalidFieldAttributeError) as context:
            F(MAX_LENGTH(50), MAX_LENGTH(100))
        
        error = context.exception
        self.assertIn("Multiple MAX_LENGTH attributes specified", str(error))
    
    def test_multiple_individual_unique_validation(self):
        """Test validation prevents multiple individual UNIQUE attributes"""
        with self.assertRaises(InvalidFieldAttributeError) as context:
            F(UNIQUE(), UNIQUE())
        
        error = context.exception
        self.assertIn("Multiple individual UNIQUE attributes specified", str(error))
    
    def test_individual_and_group_unique_validation(self):
        """Test validation prevents mixing individual and group UNIQUE"""
        with self.assertRaises(InvalidFieldAttributeError) as context:
            F(UNIQUE(), UNIQUE("group1"))
        
        error = context.exception
        self.assertIn("Cannot combine individual UNIQUE with group UNIQUE constraints", str(error))
    
    def test_multiple_group_unique_same_group_allowed(self):
        """Test that multiple UNIQUE with same group name is allowed"""
        # This should not raise an error (though it's redundant)
        descriptor = F(UNIQUE("group1"), UNIQUE("group1"))
        self.assertEqual(len(descriptor.attributes), 2)
    
    def test_multiple_group_unique_different_groups_validation(self):
        """Test validation prevents UNIQUE with different group names"""
        with self.assertRaises(InvalidFieldAttributeError) as context:
            F(UNIQUE("group1"), UNIQUE("group2"))
        
        error = context.exception
        self.assertIn("Multiple different group names specified", str(error))
    
    def test_duplicate_validator_validation(self):
        """Test validation prevents duplicate validator functions"""
        def test_validator(value):
            pass
        
        with self.assertRaises(InvalidFieldAttributeError) as context:
            F(VALIDATOR(test_validator), VALIDATOR(test_validator))
        
        error = context.exception
        self.assertIn("Duplicate validator functions specified", str(error))


class TestFieldTypeValidation(unittest.TestCase):
    """Test field type validation for attributes"""
    
    def test_max_length_with_char_field(self):
        """Test MAX_LENGTH with CharField (should work)"""
        descriptor = F(MAX_LENGTH(50))
        # This should not raise an error
        field = descriptor.apply_to_field(models.CharField)
        self.assertEqual(field.max_length, 50)
    
    def test_max_length_with_integer_field(self):
        """Test MAX_LENGTH with IntegerField (should fail)"""
        descriptor = F(MAX_LENGTH(50))
        
        with self.assertRaises(InvalidFieldAttributeError) as context:
            descriptor.apply_to_field(models.IntegerField)
        
        error = context.exception
        self.assertIn("MAX_LENGTH attribute can only be used with text-based fields", str(error))
    
    def test_on_delete_with_foreign_key(self):
        """Test ON_DELETE with ForeignKey (should work)"""
        descriptor = F(ON_DELETE(models.CASCADE))
        # This should not raise an error
        field = descriptor.apply_to_field(models.ForeignKey, to='auth.User')
        self.assertEqual(field.on_delete, models.CASCADE)
    
    def test_on_delete_with_char_field(self):
        """Test ON_DELETE with CharField (should fail)"""
        descriptor = F(ON_DELETE(models.CASCADE))
        
        with self.assertRaises(InvalidFieldAttributeError) as context:
            descriptor.apply_to_field(models.CharField)
        
        error = context.exception
        self.assertIn("ON_DELETE attribute can only be used with ForeignKey fields", str(error))
    
    def test_related_name_with_foreign_key(self):
        """Test RELATED_NAME with ForeignKey (should work)"""
        descriptor = F(RELATED_NAME("test_related"))
        # This should not raise an error
        field = descriptor.apply_to_field(models.ForeignKey, to='auth.User')
        self.assertEqual(field.related_name, "test_related")
    
    def test_related_name_with_many_to_many(self):
        """Test RELATED_NAME with ManyToManyField (should work)"""
        descriptor = F(RELATED_NAME("test_related"))
        # This should not raise an error
        field = descriptor.apply_to_field(models.ManyToManyField, to='auth.User')
        self.assertEqual(field.related_name, "test_related")
    
    def test_related_name_with_char_field(self):
        """Test RELATED_NAME with CharField (should fail)"""
        descriptor = F(RELATED_NAME("test_related"))
        
        with self.assertRaises(InvalidFieldAttributeError) as context:
            descriptor.apply_to_field(models.CharField)
        
        error = context.exception
        self.assertIn("RELATED_NAME attribute can only be used with ForeignKey or ManyToManyField", str(error))


class TestComplexAttributeCombinations(unittest.TestCase):
    """Test complex combinations of attributes"""
    
    def test_valid_char_field_combination(self):
        """Test valid combination for CharField"""
        descriptor = F(
            DESC("Test field"),
            MAX_LENGTH(100),
            DEFAULT("default_value"),
            INDEX
        )
        
        field = descriptor.apply_to_field(models.CharField)
        self.assertEqual(field.help_text, "Test field")
        self.assertEqual(field.max_length, 100)
        self.assertEqual(field.default, "default_value")
        self.assertTrue(field.db_index)
    
    def test_valid_foreign_key_combination(self):
        """Test valid combination for ForeignKey"""
        descriptor = F(
            DESC("Foreign key field"),
            ON_DELETE(models.CASCADE),
            RELATED_NAME("test_related")
        )
        
        field = descriptor.apply_to_field(models.ForeignKey, to='auth.User')
        self.assertEqual(field.help_text, "Foreign key field")
        self.assertEqual(field.on_delete, models.CASCADE)
        self.assertEqual(field.related_name, "test_related")
    
    def test_valid_primary_key_combination(self):
        """Test valid combination for primary key"""
        descriptor = F(
            PK,
            DESC("Primary key field")
        )
        
        field = descriptor.apply_to_field(models.IntegerField)
        self.assertTrue(field.primary_key)
        self.assertEqual(field.help_text, "Primary key field")
    
    def test_unique_group_combinations(self):
        """Test UNIQUE group combinations"""
        # Multiple fields with same group should be allowed
        descriptor1 = F(UNIQUE("test_group"))
        descriptor2 = F(UNIQUE("test_group"))
        
        # These should not raise errors
        field1 = descriptor1.apply_to_field(models.CharField, max_length=50)
        field2 = descriptor2.apply_to_field(models.IntegerField)
        
        # Neither field should have unique=True (handled at model level)
        self.assertFalse(field1.unique)
        self.assertFalse(field2.unique)


class TestErrorContextInformation(unittest.TestCase):
    """Test that error messages include proper context"""
    
    def test_error_includes_conflicting_attributes(self):
        """Test that errors include conflicting attributes"""
        try:
            F(PK, PK)
        except InvalidFieldAttributeError as e:
            self.assertIsNotNone(e.conflicting_attributes)
            self.assertEqual(len(e.conflicting_attributes), 2)
            # Both should be PK instances
            for attr in e.conflicting_attributes:
                self.assertIs(attr, PK)
    
    def test_error_message_formatting(self):
        """Test error message formatting"""
        try:
            F(DESC("First"), DESC("Second"))
        except InvalidFieldAttributeError as e:
            error_message = str(e)
            self.assertIn("Multiple DESC attributes specified", error_message)
            self.assertIn("Conflicting attributes:", error_message)


def run_all_tests():
    """Run all field attribute unit tests"""
    print("Running Field Attribute System Unit Tests")
    print("=" * 50)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    test_classes = [
        TestFFunction,
        TestFieldDescriptor,
        TestSingletonAttributes,
        TestParameterizedAttributes,
        TestUniqueAttribute,
        TestRelationshipAttributes,
        TestValidatorAttribute,
        TestAttributeValidation,
        TestFieldTypeValidation,
        TestComplexAttributeCombinations,
        TestErrorContextInformation,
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
        print("✅ All field attribute system unit tests passed!")
        return True
    else:
        print(f"❌ {len(result.failures)} test(s) failed, {len(result.errors)} error(s)")
        return False


if __name__ == "__main__":
    run_all_tests()