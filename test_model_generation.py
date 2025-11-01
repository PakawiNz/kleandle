#!/usr/bin/env python3
"""
Unit tests for model generation and caching system.

Tests ModelCache functionality, Django model creation from field definitions,
table name validation, error handling, and unique_together constraint generation.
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

from django_type_wrapper.model_cache import ModelCache
from django_type_wrapper.field_definition import FieldDefinition
from django_type_wrapper.fields import F, DESC, PK, INDEX, MAX_LENGTH, DEFAULT, UNIQUE, ON_DELETE, RELATED_NAME
from django_type_wrapper.exceptions import ModelGenerationError


class TestModelCache(unittest.TestCase):
    """Test ModelCache functionality"""
    
    def setUp(self):
        """Clear cache before each test"""
        ModelCache._cache = {}
    
    def tearDown(self):
        """Clear cache after each test"""
        ModelCache._cache = {}
    
    def test_cache_initially_empty(self):
        """Test that cache is initially empty"""
        self.assertEqual(len(ModelCache._cache), 0)
    
    def test_get_or_create_model_creates_new(self):
        """Test that get_or_create_model creates new model when not cached"""
        # Create a simple wrapper class
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'name': FieldDefinition('name', str, F(MAX_LENGTH(50))),
            }
        
        # Should create new model
        model = ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel')
        
        self.assertIsNotNone(model)
        self.assertTrue(issubclass(model, models.Model))
        self.assertEqual(model.__name__, 'TestModel')
        self.assertEqual(len(ModelCache._cache), 1)
    
    def test_get_or_create_model_returns_cached(self):
        """Test that get_or_create_model returns cached model"""
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'name': FieldDefinition('name', str, F(MAX_LENGTH(50))),
            }
        
        # Create model first time
        model1 = ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel')
        
        # Should return same model from cache
        model2 = ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel')
        
        self.assertIs(model1, model2)
        self.assertEqual(len(ModelCache._cache), 1)
    
    def test_different_wrapper_classes_create_different_models(self):
        """Test that different wrapper classes create different cached models"""
        class TestWrapper1:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'name': FieldDefinition('name', str, F(MAX_LENGTH(50))),
            }
        
        class TestWrapper2:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'title': FieldDefinition('title', str, F(MAX_LENGTH(100))),
            }
        
        model1 = ModelCache.get_or_create_model(TestWrapper1, 'testapp.TestModel1')
        model2 = ModelCache.get_or_create_model(TestWrapper2, 'testapp.TestModel2')
        
        self.assertIsNot(model1, model2)
        self.assertEqual(len(ModelCache._cache), 2)
    
    def test_same_wrapper_different_table_creates_different_models(self):
        """Test that same wrapper with different table names creates different models"""
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'name': FieldDefinition('name', str, F(MAX_LENGTH(50))),
            }
        
        model1 = ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel1')
        model2 = ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel2')
        
        self.assertIsNot(model1, model2)
        self.assertEqual(model1.__name__, 'TestModel1')
        self.assertEqual(model2.__name__, 'TestModel2')
        self.assertEqual(len(ModelCache._cache), 2)


class TestModelGeneration(unittest.TestCase):
    """Test Django model generation from field definitions"""
    
    def setUp(self):
        """Clear cache before each test"""
        ModelCache._cache = {}
    
    def tearDown(self):
        """Clear cache after each test"""
        ModelCache._cache = {}
    
    def test_basic_model_generation(self):
        """Test basic model generation with simple fields"""
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'name': FieldDefinition('name', str, F(MAX_LENGTH(50))),
                'is_active': FieldDefinition('is_active', bool, F(DEFAULT(True))),
            }
        
        model = ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel')
        
        # Check model properties
        self.assertEqual(model.__name__, 'TestModel')
        self.assertEqual(model._meta.app_label, 'testapp')
        self.assertEqual(model._meta.db_table, 'testapp_testmodel')
        
        # Check fields
        fields = {f.name: f for f in model._meta.fields}
        
        self.assertIn('id', fields)
        self.assertIsInstance(fields['id'], models.IntegerField)
        self.assertTrue(fields['id'].primary_key)
        
        self.assertIn('name', fields)
        self.assertIsInstance(fields['name'], models.CharField)
        self.assertEqual(fields['name'].max_length, 50)
        
        self.assertIn('is_active', fields)
        self.assertIsInstance(fields['is_active'], models.BooleanField)
        self.assertEqual(fields['is_active'].default, True)
    
    def test_model_generation_with_optional_fields(self):
        """Test model generation with optional fields"""
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'name': FieldDefinition('name', str, F(MAX_LENGTH(50))),
                'description': FieldDefinition('description', Optional[str], F(MAX_LENGTH(200))),
            }
        
        model = ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel')
        
        fields = {f.name: f for f in model._meta.fields}
        
        # Required field
        self.assertFalse(fields['name'].null)
        self.assertFalse(fields['name'].blank)
        
        # Optional field
        self.assertTrue(fields['description'].null)
        self.assertTrue(fields['description'].blank)
    
    def test_model_generation_with_various_field_types(self):
        """Test model generation with various field types"""
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'name': FieldDefinition('name', str, F(MAX_LENGTH(50))),
                'age': FieldDefinition('age', int),
                'height': FieldDefinition('height', float),
                'is_active': FieldDefinition('is_active', bool),
                'created_at': FieldDefinition('created_at', datetime.datetime),
                'birth_date': FieldDefinition('birth_date', datetime.date),
                'metadata': FieldDefinition('metadata', dict),
            }
        
        model = ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel')
        
        fields = {f.name: f for f in model._meta.fields}
        
        self.assertIsInstance(fields['name'], models.CharField)
        self.assertIsInstance(fields['age'], models.IntegerField)
        self.assertIsInstance(fields['height'], models.FloatField)
        self.assertIsInstance(fields['is_active'], models.BooleanField)
        self.assertIsInstance(fields['created_at'], models.DateTimeField)
        self.assertIsInstance(fields['birth_date'], models.DateField)
        self.assertIsInstance(fields['metadata'], models.JSONField)
    
    def test_model_generation_with_field_attributes(self):
        """Test model generation with field attributes"""
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'username': FieldDefinition('username', str, F(
                    DESC("User's login name"),
                    MAX_LENGTH(50),
                    INDEX,
                    UNIQUE()
                )),
                'email': FieldDefinition('email', str, F(
                    DESC("User's email"),
                    MAX_LENGTH(100),
                    DEFAULT("user@example.com")
                )),
            }
        
        model = ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel')
        
        fields = {f.name: f for f in model._meta.fields}
        
        # Check username field attributes
        username_field = fields['username']
        self.assertEqual(username_field.help_text, "User's login name")
        self.assertEqual(username_field.max_length, 50)
        self.assertTrue(username_field.db_index)
        self.assertTrue(username_field.unique)
        
        # Check email field attributes
        email_field = fields['email']
        self.assertEqual(email_field.help_text, "User's email")
        self.assertEqual(email_field.max_length, 100)
        self.assertEqual(email_field.default, "user@example.com")


class TestRelationshipModelGeneration(unittest.TestCase):
    """Test model generation with relationships"""
    
    def setUp(self):
        """Clear cache and set up test models"""
        ModelCache._cache = {}
        
        # Create a target model for relationships
        class TargetModel(models.Model):
            name = models.CharField(max_length=50)
            
            class Meta:
                app_label = 'test'
        
        self.TargetModel = TargetModel
    
    def tearDown(self):
        """Clear cache after each test"""
        ModelCache._cache = {}
    
    def test_foreign_key_model_generation(self):
        """Test model generation with foreign key relationships"""
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'name': FieldDefinition('name', str, F(MAX_LENGTH(50))),
                'target': FieldDefinition('target', self.TargetModel, F(
                    ON_DELETE(models.CASCADE),
                    RELATED_NAME("test_objects")
                )),
            }
        
        model = ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel')
        
        fields = {f.name: f for f in model._meta.fields}
        
        target_field = fields['target']
        self.assertIsInstance(target_field, models.ForeignKey)
        self.assertEqual(target_field.related_model, self.TargetModel)
        self.assertEqual(target_field.on_delete, models.CASCADE)
        self.assertEqual(target_field.related_name, "test_objects")
    
    def test_optional_foreign_key_model_generation(self):
        """Test model generation with optional foreign key"""
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'name': FieldDefinition('name', str, F(MAX_LENGTH(50))),
                'target': FieldDefinition('target', Optional[self.TargetModel]),
            }
        
        model = ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel')
        
        fields = {f.name: f for f in model._meta.fields}
        
        target_field = fields['target']
        self.assertIsInstance(target_field, models.ForeignKey)
        self.assertTrue(target_field.null)
        self.assertTrue(target_field.blank)
        self.assertEqual(target_field.on_delete, models.SET_NULL)  # Default for optional FK
    
    def test_many_to_many_model_generation(self):
        """Test model generation with many-to-many relationships"""
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'name': FieldDefinition('name', str, F(MAX_LENGTH(50))),
                'targets': FieldDefinition('targets', List[self.TargetModel], F(
                    RELATED_NAME("test_objects")
                )),
            }
        
        model = ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel')
        
        # Many-to-many fields are not in _meta.fields, they're in _meta.many_to_many
        m2m_fields = {f.name: f for f in model._meta.many_to_many}
        
        targets_field = m2m_fields['targets']
        self.assertIsInstance(targets_field, models.ManyToManyField)
        self.assertEqual(targets_field.related_model, self.TargetModel)
        self.assertEqual(targets_field.related_name, "test_objects")
    
    def test_string_reference_model_generation(self):
        """Test model generation with string references"""
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'name': FieldDefinition('name', str, F(MAX_LENGTH(50))),
                'parent': FieldDefinition('parent', 'self'),  # String reference
            }
        
        # Mock the string reference in field definition
        TestWrapper._field_definitions['parent'].related_model = 'TestModel'
        TestWrapper._field_definitions['parent'].django_field_class = models.ForeignKey
        TestWrapper._field_definitions['parent'].is_relationship = True
        
        model = ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel')
        
        fields = {f.name: f for f in model._meta.fields}
        
        parent_field = fields['parent']
        self.assertIsInstance(parent_field, models.ForeignKey)
        self.assertEqual(parent_field.remote_field.model, 'TestModel')


class TestUniqueTogetherGeneration(unittest.TestCase):
    """Test unique_together constraint generation from UNIQUE groups"""
    
    def setUp(self):
        """Clear cache before each test"""
        ModelCache._cache = {}
    
    def tearDown(self):
        """Clear cache after each test"""
        ModelCache._cache = {}
    
    def test_unique_together_single_group(self):
        """Test unique_together generation for single group"""
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'customer_id': FieldDefinition('customer_id', int, F(UNIQUE("customer_order"))),
                'order_number': FieldDefinition('order_number', str, F(MAX_LENGTH(20), UNIQUE("customer_order"))),
                'status': FieldDefinition('status', str, F(MAX_LENGTH(20))),
            }
        
        model = ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel')
        
        # Check unique_together constraints
        unique_together = model._meta.unique_together
        self.assertEqual(len(unique_together), 1)
        
        # Convert to set for easier comparison (order doesn't matter)
        constraint_set = set(unique_together[0])
        expected_set = {'customer_id', 'order_number'}
        self.assertEqual(constraint_set, expected_set)
    
    def test_unique_together_multiple_groups(self):
        """Test unique_together generation for multiple groups"""
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'customer_id': FieldDefinition('customer_id', int, F(UNIQUE("customer_order"))),
                'order_number': FieldDefinition('order_number', str, F(MAX_LENGTH(20), UNIQUE("customer_order"))),
                'product_id': FieldDefinition('product_id', int, F(UNIQUE("product_location"))),
                'warehouse': FieldDefinition('warehouse', str, F(MAX_LENGTH(10), UNIQUE("product_location"))),
            }
        
        model = ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel')
        
        # Check unique_together constraints
        unique_together = model._meta.unique_together
        self.assertEqual(len(unique_together), 2)
        
        # Convert to sets for easier comparison
        constraint_sets = [set(constraint) for constraint in unique_together]
        expected_sets = [
            {'customer_id', 'order_number'},
            {'product_id', 'warehouse'}
        ]
        
        for expected_set in expected_sets:
            self.assertIn(expected_set, constraint_sets)
    
    def test_unique_together_with_individual_unique(self):
        """Test model with both unique_together and individual unique constraints"""
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'username': FieldDefinition('username', str, F(MAX_LENGTH(50), UNIQUE())),  # Individual unique
                'customer_id': FieldDefinition('customer_id', int, F(UNIQUE("customer_order"))),  # Group unique
                'order_number': FieldDefinition('order_number', str, F(MAX_LENGTH(20), UNIQUE("customer_order"))),
            }
        
        model = ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel')
        
        # Check individual unique constraint
        fields = {f.name: f for f in model._meta.fields}
        self.assertTrue(fields['username'].unique)
        
        # Check that group unique fields don't have individual unique=True
        self.assertFalse(fields['customer_id'].unique)
        self.assertFalse(fields['order_number'].unique)
        
        # Check unique_together constraint
        unique_together = model._meta.unique_together
        self.assertEqual(len(unique_together), 1)
        constraint_set = set(unique_together[0])
        expected_set = {'customer_id', 'order_number'}
        self.assertEqual(constraint_set, expected_set)
    
    def test_no_unique_together_for_single_field_groups(self):
        """Test that single field groups don't create unique_together"""
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'code': FieldDefinition('code', str, F(MAX_LENGTH(20), UNIQUE("single_group"))),
                'name': FieldDefinition('name', str, F(MAX_LENGTH(100))),
            }
        
        model = ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel')
        
        # Should not create unique_together for single field
        unique_together = model._meta.unique_together
        self.assertEqual(len(unique_together), 0)
        
        # The field should not have individual unique=True either (current behavior)
        fields = {f.name: f for f in model._meta.fields}
        self.assertFalse(fields['code'].unique)


class TestTableNameValidation(unittest.TestCase):
    """Test table name validation"""
    
    def setUp(self):
        """Clear cache before each test"""
        ModelCache._cache = {}
    
    def tearDown(self):
        """Clear cache after each test"""
        ModelCache._cache = {}
    
    def test_valid_table_name_format(self):
        """Test valid table name format (app.ModelName)"""
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'name': FieldDefinition('name', str, F(MAX_LENGTH(50))),
            }
        
        # These should not raise errors
        valid_table_names = [
            'myapp.MyModel',
            'testapp.TestModel',
            'app123.Model456',
            'my_app.MyModel',
        ]
        
        for table_name in valid_table_names:
            with self.subTest(table_name=table_name):
                model = ModelCache.get_or_create_model(TestWrapper, table_name)
                self.assertIsNotNone(model)
    
    def test_invalid_table_name_format(self):
        """Test invalid table name formats raise ModelGenerationError"""
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'name': FieldDefinition('name', str, F(MAX_LENGTH(50))),
            }
        
        invalid_table_names = [
            'InvalidFormat',  # No dot
            '.ModelName',     # No app name
            'app.',           # No model name
            '',               # Empty string
            'app.model.extra', # Too many dots
        ]
        
        for table_name in invalid_table_names:
            with self.subTest(table_name=table_name):
                with self.assertRaises(ModelGenerationError):
                    ModelCache.get_or_create_model(TestWrapper, table_name)
    
    def test_table_name_parsing(self):
        """Test that table names are parsed correctly"""
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'name': FieldDefinition('name', str, F(MAX_LENGTH(50))),
            }
        
        model = ModelCache.get_or_create_model(TestWrapper, 'myapp.MyModel')
        
        self.assertEqual(model.__name__, 'MyModel')
        self.assertEqual(model._meta.app_label, 'myapp')
        self.assertEqual(model._meta.db_table, 'myapp_mymodel')


class TestErrorHandling(unittest.TestCase):
    """Test error handling and error messages"""
    
    def setUp(self):
        """Clear cache before each test"""
        ModelCache._cache = {}
    
    def tearDown(self):
        """Clear cache after each test"""
        ModelCache._cache = {}
    
    def test_model_generation_error_with_context(self):
        """Test ModelGenerationError includes proper context"""
        class TestWrapper:
            _field_definitions = {}  # Empty field definitions should cause error
        
        with self.assertRaises(ModelGenerationError) as context:
            ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel')
        
        error = context.exception
        # Error should include context information
        self.assertIsNotNone(str(error))
    
    def test_field_creation_error_handling(self):
        """Test error handling during field creation"""
        # Create a field definition that will cause an error
        class BadFieldDefinition:
            def __init__(self):
                self.name = 'bad_field'
            
            def create_django_field(self):
                raise ValueError("Simulated field creation error")
        
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
                'bad_field': BadFieldDefinition(),
            }
        
        with self.assertRaises(ModelGenerationError) as context:
            ModelCache.get_or_create_model(TestWrapper, 'testapp.TestModel')
        
        error = context.exception
        self.assertIn("Failed to create field 'bad_field'", str(error))
    
    def test_invalid_table_format_error_message(self):
        """Test error message for invalid table format"""
        class TestWrapper:
            _field_definitions = {
                'id': FieldDefinition('id', int, F(PK)),
            }
        
        with self.assertRaises(ModelGenerationError) as context:
            ModelCache.get_or_create_model(TestWrapper, 'InvalidFormat')
        
        error = context.exception
        self.assertIn("Invalid table format", str(error))
        self.assertIn("Expected 'app.ModelName'", str(error))


def run_all_tests():
    """Run all model generation unit tests"""
    print("Running Model Generation System Unit Tests")
    print("=" * 50)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    test_classes = [
        TestModelCache,
        TestModelGeneration,
        TestRelationshipModelGeneration,
        TestUniqueTogetherGeneration,
        TestTableNameValidation,
        TestErrorHandling,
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
        print("✅ All model generation system unit tests passed!")
        return True
    else:
        print(f"❌ {len(result.failures)} test(s) failed, {len(result.errors)} error(s)")
        return False


if __name__ == "__main__":
    run_all_tests()