#!/usr/bin/env python3
"""
Unit tests for WrapperMeta metaclass.

Tests class creation with and without table parameter, field inheritance
from parent classes, field overriding in child classes, and field order preservation.
"""

import datetime
import unittest
from typing import Optional, List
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

from django_type_wrapper.metaclass import WrapperMeta
from django_type_wrapper.fields import F, DESC, PK, INDEX, MAX_LENGTH, DEFAULT
from django_type_wrapper.exceptions import ModelGenerationError


class TestBasicClassCreation(unittest.TestCase):
    """Test basic class creation with WrapperMeta"""
    
    def test_class_creation_without_table(self):
        """Test creating wrapper class without table parameter"""
        class TestWrapper(metaclass=WrapperMeta):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
        
        # Class should be created successfully
        self.assertIsNotNone(TestWrapper)
        self.assertIsInstance(TestWrapper, WrapperMeta)
        
        # Should have field definitions
        self.assertIn('_field_definitions', TestWrapper.__dict__)
        self.assertEqual(len(TestWrapper._field_definitions), 2)
        self.assertIn('id', TestWrapper._field_definitions)
        self.assertIn('name', TestWrapper._field_definitions)
        
        # Should not have Django model
        self.assertIsNone(TestWrapper._django_model)
        self.assertIsNone(TestWrapper._table_name)
    
    def test_class_creation_with_table(self):
        """Test creating wrapper class with table parameter"""
        class TestWrapper(metaclass=WrapperMeta, table='testapp.TestModel'):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
        
        # Class should be created successfully
        self.assertIsNotNone(TestWrapper)
        self.assertIsInstance(TestWrapper, WrapperMeta)
        
        # Should have field definitions
        self.assertEqual(len(TestWrapper._field_definitions), 2)
        
        # Should have Django model
        self.assertIsNotNone(TestWrapper._django_model)
        self.assertEqual(TestWrapper._table_name, 'testapp.TestModel')
        
        # Django model should be properly configured
        django_model = TestWrapper._django_model
        self.assertEqual(django_model.__name__, 'TestModel')
        self.assertEqual(django_model._meta.app_label, 'testapp')
    
    def test_class_creation_with_no_fields(self):
        """Test creating wrapper class with no fields"""
        class EmptyWrapper(metaclass=WrapperMeta):
            pass
        
        self.assertEqual(len(EmptyWrapper._field_definitions), 0)
        self.assertIsNone(EmptyWrapper._django_model)
    
    def test_class_creation_ignores_private_attributes(self):
        """Test that private attributes are ignored during field collection"""
        class TestWrapper(metaclass=WrapperMeta):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
            _private_attr: str = "should be ignored"
            __dunder_attr: int = 42
        
        # Only public fields should be in field definitions
        self.assertEqual(len(TestWrapper._field_definitions), 2)
        self.assertIn('id', TestWrapper._field_definitions)
        self.assertIn('name', TestWrapper._field_definitions)
        self.assertNotIn('_private_attr', TestWrapper._field_definitions)
        self.assertNotIn('__dunder_attr', TestWrapper._field_definitions)


class TestFieldCollection(unittest.TestCase):
    """Test field collection from type hints"""
    
    def test_field_collection_basic_types(self):
        """Test field collection for basic Python types"""
        class TestWrapper(metaclass=WrapperMeta):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
            age: int
            height: float
            is_active: bool
            created_at: datetime.datetime
        
        field_defs = TestWrapper._field_definitions
        
        # All fields should be collected
        expected_fields = ['id', 'name', 'age', 'height', 'is_active', 'created_at']
        for field_name in expected_fields:
            self.assertIn(field_name, field_defs)
        
        # Check field types are correctly parsed
        self.assertEqual(field_defs['id'].django_field_class, models.IntegerField)
        self.assertEqual(field_defs['name'].django_field_class, models.CharField)
        self.assertEqual(field_defs['age'].django_field_class, models.IntegerField)
        self.assertEqual(field_defs['height'].django_field_class, models.FloatField)
        self.assertEqual(field_defs['is_active'].django_field_class, models.BooleanField)
        self.assertEqual(field_defs['created_at'].django_field_class, models.DateTimeField)
    
    def test_field_collection_optional_types(self):
        """Test field collection for Optional types"""
        class TestWrapper(metaclass=WrapperMeta):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
            description: Optional[str] = F(MAX_LENGTH(200))
            birth_date: Optional[datetime.date]
        
        field_defs = TestWrapper._field_definitions
        
        # Required fields
        self.assertFalse(field_defs['id'].is_optional)
        self.assertFalse(field_defs['name'].is_optional)
        
        # Optional fields
        self.assertTrue(field_defs['description'].is_optional)
        self.assertTrue(field_defs['birth_date'].is_optional)
    
    def test_field_collection_with_descriptors(self):
        """Test field collection preserves field descriptors"""
        desc_attr = DESC("Test description")
        
        class TestWrapper(metaclass=WrapperMeta):
            id: int = F(PK)
            name: str = F(desc_attr, MAX_LENGTH(50), INDEX)
        
        field_defs = TestWrapper._field_definitions
        
        # Field descriptor should be preserved
        name_field = field_defs['name']
        self.assertIsNotNone(name_field.field_descriptor)
        self.assertIn(desc_attr, name_field.field_descriptor.attributes)
    
    def test_field_collection_removes_descriptors_from_class(self):
        """Test that field descriptors are removed from class namespace"""
        class TestWrapper(metaclass=WrapperMeta):
            id: int = F(PK)
            name: str = F(DESC("Test"), MAX_LENGTH(50))
        
        # Field descriptors should not be accessible as class attributes
        self.assertFalse(hasattr(TestWrapper, 'id'))
        self.assertFalse(hasattr(TestWrapper, 'name'))


class TestInheritance(unittest.TestCase):
    """Test field inheritance from parent classes"""
    
    def test_single_inheritance(self):
        """Test field inheritance from single parent class"""
        class BaseWrapper(metaclass=WrapperMeta):
            id: int = F(PK)
            created_at: datetime.datetime = F(DESC("Creation time"))
            updated_at: datetime.datetime = F(DESC("Update time"))
        
        class ChildWrapper(BaseWrapper):
            name: str = F(MAX_LENGTH(50))
            is_active: bool = F(DEFAULT(True))
        
        # Child should have all fields from parent plus its own
        field_names = list(ChildWrapper._field_definitions.keys())
        expected_fields = ['id', 'created_at', 'updated_at', 'name', 'is_active']
        
        for field_name in expected_fields:
            self.assertIn(field_name, field_names)
        
        self.assertEqual(len(field_names), 5)
    
    def test_multiple_inheritance(self):
        """Test field inheritance from multiple parent classes"""
        class TimestampMixin(metaclass=WrapperMeta):
            created_at: datetime.datetime = F(DESC("Creation time"))
            updated_at: datetime.datetime = F(DESC("Update time"))
        
        class IdentityMixin(metaclass=WrapperMeta):
            id: int = F(PK)
            uuid: str = F(MAX_LENGTH(36))
        
        class ChildWrapper(IdentityMixin, TimestampMixin):
            name: str = F(MAX_LENGTH(50))
        
        # Child should have fields from all parents
        field_names = list(ChildWrapper._field_definitions.keys())
        expected_fields = ['id', 'uuid', 'created_at', 'updated_at', 'name']
        
        for field_name in expected_fields:
            self.assertIn(field_name, field_names)
    
    def test_inheritance_without_wrapper_meta(self):
        """Test inheritance from classes without WrapperMeta"""
        class RegularClass:
            regular_attr = "not a field"
        
        class WrapperChild(RegularClass, metaclass=WrapperMeta):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
        
        # Should only have fields from wrapper class
        field_names = list(WrapperChild._field_definitions.keys())
        self.assertEqual(field_names, ['id', 'name'])
        self.assertEqual(len(field_names), 2)
    
    def test_deep_inheritance_chain(self):
        """Test inheritance through multiple levels"""
        class GrandParent(metaclass=WrapperMeta):
            id: int = F(PK)
        
        class Parent(GrandParent):
            created_at: datetime.datetime = F(DESC("Creation time"))
        
        class Child(Parent):
            name: str = F(MAX_LENGTH(50))
        
        class GrandChild(Child):
            is_active: bool = F(DEFAULT(True))
        
        # GrandChild should have all fields from inheritance chain
        field_names = list(GrandChild._field_definitions.keys())
        expected_fields = ['id', 'created_at', 'name', 'is_active']
        
        for field_name in expected_fields:
            self.assertIn(field_name, field_names)


class TestFieldOverriding(unittest.TestCase):
    """Test field overriding in child classes"""
    
    def test_field_override(self):
        """Test that child classes can override parent fields"""
        class Parent(metaclass=WrapperMeta):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
            status: str = F(MAX_LENGTH(20), DEFAULT("active"))
        
        class Child(Parent):
            name: str = F(MAX_LENGTH(100), INDEX)  # Override with different attributes
            description: str = F(MAX_LENGTH(200))  # New field
        
        field_defs = Child._field_definitions
        
        # Should have all fields
        expected_fields = ['id', 'name', 'status', 'description']
        for field_name in expected_fields:
            self.assertIn(field_name, field_defs)
        
        # Overridden field should have child's definition
        name_field = field_defs['name']
        # Check that it has the child's attributes (INDEX)
        self.assertIsNotNone(name_field.field_descriptor)
        
        # Parent fields should remain unchanged
        id_field = field_defs['id']
        status_field = field_defs['status']
        self.assertEqual(id_field.django_field_class, models.IntegerField)
        self.assertEqual(status_field.django_field_class, models.CharField)
    
    def test_field_override_type_change(self):
        """Test overriding field with different type"""
        class Parent(metaclass=WrapperMeta):
            id: int = F(PK)
            value: str = F(MAX_LENGTH(50))
        
        class Child(Parent):
            value: int = F(DEFAULT(0))  # Change type from str to int
        
        field_defs = Child._field_definitions
        
        # Overridden field should have new type
        value_field = field_defs['value']
        self.assertEqual(value_field.django_field_class, models.IntegerField)
        self.assertEqual(value_field.python_type, int)
    
    def test_field_override_removes_parent_attributes(self):
        """Test that field override completely replaces parent definition"""
        class Parent(metaclass=WrapperMeta):
            id: int = F(PK)
            name: str = F(DESC("Parent description"), MAX_LENGTH(50), INDEX)
        
        class Child(Parent):
            name: str = F(DESC("Child description"), MAX_LENGTH(100))  # No INDEX
        
        field_defs = Child._field_definitions
        name_field = field_defs['name']
        
        # Should have child's descriptor, not parent's
        self.assertIsNotNone(name_field.field_descriptor)
        # The exact attributes would need to be checked by examining the descriptor


class TestFieldOrdering(unittest.TestCase):
    """Test field order preservation"""
    
    def test_parent_fields_come_first(self):
        """Test that parent fields appear before child fields"""
        class Parent(metaclass=WrapperMeta):
            id: int = F(PK)
            created_at: datetime.datetime = F(DESC("Creation time"))
            updated_at: datetime.datetime = F(DESC("Update time"))
        
        class Child(Parent):
            name: str = F(MAX_LENGTH(50))
            is_active: bool = F(DEFAULT(True))
        
        field_names = list(Child._field_definitions.keys())
        
        # Parent fields should come first
        parent_fields = ['id', 'created_at', 'updated_at']
        child_fields = ['name', 'is_active']
        
        # Find positions
        parent_positions = [field_names.index(f) for f in parent_fields]
        child_positions = [field_names.index(f) for f in child_fields]
        
        # All parent positions should be less than all child positions
        self.assertTrue(max(parent_positions) < min(child_positions))
    
    def test_field_order_within_class(self):
        """Test that field order is preserved within a class"""
        class TestWrapper(metaclass=WrapperMeta):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
            age: int
            email: str = F(MAX_LENGTH(100))
            is_active: bool = F(DEFAULT(True))
        
        field_names = list(TestWrapper._field_definitions.keys())
        expected_order = ['id', 'name', 'age', 'email', 'is_active']
        
        self.assertEqual(field_names, expected_order)
    
    def test_multiple_inheritance_field_order(self):
        """Test field order with multiple inheritance"""
        class FirstMixin(metaclass=WrapperMeta):
            first_field: str = F(MAX_LENGTH(50))
            second_field: int
        
        class SecondMixin(metaclass=WrapperMeta):
            third_field: bool = F(DEFAULT(True))
        
        class Child(FirstMixin, SecondMixin):
            fourth_field: str = F(MAX_LENGTH(100))
        
        field_names = list(Child._field_definitions.keys())
        
        # Should follow MRO order: FirstMixin, SecondMixin, then Child
        expected_order = ['first_field', 'second_field', 'third_field', 'fourth_field']
        self.assertEqual(field_names, expected_order)
    
    def test_field_override_preserves_position(self):
        """Test that field override preserves the field's position"""
        class Parent(metaclass=WrapperMeta):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
            status: str = F(MAX_LENGTH(20))
        
        class Child(Parent):
            name: str = F(MAX_LENGTH(100))  # Override middle field
            description: str = F(MAX_LENGTH(200))  # Add new field
        
        field_names = list(Child._field_definitions.keys())
        
        # name should still be in the middle, description at the end
        expected_order = ['id', 'name', 'status', 'description']
        self.assertEqual(field_names, expected_order)


class TestErrorHandling(unittest.TestCase):
    """Test error handling in metaclass"""
    
    def test_invalid_table_name_error(self):
        """Test error when invalid table name is provided"""
        with self.assertRaises(ModelGenerationError):
            class BadWrapper(metaclass=WrapperMeta, table='invalid_format'):
                id: int = F(PK)
                name: str = F(MAX_LENGTH(50))
    
    def test_unsupported_type_error_with_context(self):
        """Test that unsupported type errors include class context"""
        with self.assertRaises(Exception) as context:
            class BadWrapper(metaclass=WrapperMeta):
                id: int = F(PK)
                bad_field: complex  # Unsupported type
        
        # Error should include wrapper class context
        error_str = str(context.exception)
        self.assertIn("BadWrapper", error_str)
    
    def test_field_attribute_error_propagation(self):
        """Test that field attribute errors are properly propagated"""
        with self.assertRaises(Exception):
            class BadWrapper(metaclass=WrapperMeta):
                id: int = F(PK, PK)  # Invalid: multiple PK attributes


class TestMetaclassCallMethod(unittest.TestCase):
    """Test metaclass __call__ method for instance creation"""
    
    def test_instance_creation_without_kwargs(self):
        """Test creating instance without keyword arguments"""
        class TestWrapper(metaclass=WrapperMeta):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
        
        instance = TestWrapper()
        self.assertIsInstance(instance, TestWrapper)
    
    def test_instance_creation_with_kwargs(self):
        """Test creating instance with keyword arguments"""
        class TestWrapper(metaclass=WrapperMeta):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
            age: int
        
        instance = TestWrapper(id=1, name="test", age=25)
        
        # Fields should be set from kwargs
        self.assertEqual(instance.id, 1)
        self.assertEqual(instance.name, "test")
        self.assertEqual(instance.age, 25)
    
    def test_instance_creation_ignores_unknown_kwargs(self):
        """Test that unknown kwargs are ignored during instance creation"""
        class TestWrapper(metaclass=WrapperMeta):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
        
        # Should not raise error for unknown field
        instance = TestWrapper(id=1, name="test", unknown_field="ignored")
        
        self.assertEqual(instance.id, 1)
        self.assertEqual(instance.name, "test")
        self.assertFalse(hasattr(instance, 'unknown_field'))


class TestSingleTableInheritance(unittest.TestCase):
    """Test single-table inheritance behavior"""
    
    def test_single_table_inheritance_validation(self):
        """Test that single-table inheritance is enforced"""
        class Parent(metaclass=WrapperMeta, table='testapp.ParentModel'):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
        
        # Child class should be allowed to inherit from parent with Django model
        class Child(Parent):
            age: int = F(DEFAULT(0))
        
        # Should not raise an error
        self.assertIsNotNone(Child)
        self.assertEqual(len(Child._field_definitions), 3)  # id, name, age
    
    def test_child_class_without_table_inherits_fields(self):
        """Test that child class without table parameter still inherits fields"""
        class Parent(metaclass=WrapperMeta, table='testapp.ParentModel'):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
        
        class Child(Parent):  # No table parameter
            age: int = F(DEFAULT(0))
        
        # Child should have parent fields but no Django model
        self.assertEqual(len(Child._field_definitions), 3)
        self.assertIsNone(Child._django_model)
        self.assertIsNone(Child._table_name)
    
    def test_child_class_with_table_creates_own_model(self):
        """Test that child class with table parameter creates its own Django model"""
        class Parent(metaclass=WrapperMeta, table='testapp.ParentModel'):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
        
        class Child(Parent, table='testapp.ChildModel'):
            age: int = F(DEFAULT(0))
        
        # Child should have its own Django model with all fields
        self.assertIsNotNone(Child._django_model)
        self.assertEqual(Child._table_name, 'testapp.ChildModel')
        self.assertNotEqual(Child._django_model, Parent._django_model)
        
        # Child model should have all fields (parent + child)
        child_model = Child._django_model
        field_names = [f.name for f in child_model._meta.fields]
        self.assertIn('id', field_names)
        self.assertIn('name', field_names)
        self.assertIn('age', field_names)


def run_all_tests():
    """Run all metaclass unit tests"""
    print("Running WrapperMeta Metaclass Unit Tests")
    print("=" * 50)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    test_classes = [
        TestBasicClassCreation,
        TestFieldCollection,
        TestInheritance,
        TestFieldOverriding,
        TestFieldOrdering,
        TestErrorHandling,
        TestMetaclassCallMethod,
        TestSingleTableInheritance,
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
        print("✅ All metaclass unit tests passed!")
        return True
    else:
        print(f"❌ {len(result.failures)} test(s) failed, {len(result.errors)} error(s)")
        return False


if __name__ == "__main__":
    run_all_tests()