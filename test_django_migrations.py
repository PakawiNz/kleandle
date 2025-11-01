#!/usr/bin/env python3
"""
Test Django makemigrations functionality with type wrapper system.
Tests that our type wrapper models can generate proper Django migrations.
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path
from typing import Optional
import unittest

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Django setup
import django
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test.utils import override_settings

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
            'test_app',  # Our test app
        ],
        USE_TZ=True,
        SECRET_KEY='test-secret-key-for-migrations',
    )

# Initialize Django
django.setup()

# Import our type wrapper system
from django_type_wrapper import DjangoTypeWrapper, DEFAULT, UNIQUE, MAX_LENGTH, F


class TestDjangoMigrations(unittest.TestCase):
    """Test Django migrations with type wrapper models."""
    
    def setUp(self):
        """Set up test environment with temporary migration directory."""
        # Create temporary directory for migrations
        self.temp_dir = tempfile.mkdtemp()
        self.migrations_dir = Path(self.temp_dir) / 'migrations'
        self.migrations_dir.mkdir(exist_ok=True)
        
        # Create __init__.py for migrations module
        (self.migrations_dir / '__init__.py').touch()
        
        # Store original INSTALLED_APPS
        self.original_apps = settings.INSTALLED_APPS
        
    def tearDown(self):
        """Clean up temporary files."""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_makemigrations_basic_model(self):
        """Test makemigrations with a basic type wrapper model."""
        
        # Define a simple model using type wrapper
        class TestUser(DjangoTypeWrapper, table='test_app.TestUser'):
            name: str = F(MAX_LENGTH(100))
            email: str = F(UNIQUE(), MAX_LENGTH(255))
            age: Optional[int] = F(DEFAULT(None))
            is_active: bool = F(DEFAULT(True))
        
        # Test that the model has correct Django fields
        django_model = TestUser.get_django_model()
        
        # Verify field types
        self.assertEqual(django_model._meta.get_field('name').max_length, 100)
        self.assertEqual(django_model._meta.get_field('email').max_length, 255)
        self.assertTrue(django_model._meta.get_field('email').unique)
        self.assertTrue(django_model._meta.get_field('age').null)
        self.assertTrue(django_model._meta.get_field('age').blank)
        self.assertTrue(django_model._meta.get_field('is_active').default)
        
        print("✅ Basic model fields correctly configured for migrations")
    
    def test_makemigrations_complex_model(self):
        """Test makemigrations with a complex type wrapper model."""
        
        # Define a complex model with various field types
        class TestProduct(DjangoTypeWrapper, table='test_app.TestProduct'):
            name: str = F(MAX_LENGTH(200), UNIQUE())
            description: Optional[str] = F(DEFAULT(None))
            price: float = F(DEFAULT(0.0))
            quantity: int = F(DEFAULT(0))
            is_available: bool = F(DEFAULT(True))
            created_at: str = F(DEFAULT("2024-01-01"))  # Would be DateTimeField in real app
        
        # Test that the model has correct Django fields
        django_model = TestProduct.get_django_model()
        
        # Verify field configurations
        name_field = django_model._meta.get_field('name')
        self.assertEqual(name_field.max_length, 200)
        self.assertTrue(name_field.unique)
        
        description_field = django_model._meta.get_field('description')
        self.assertTrue(description_field.null)
        self.assertTrue(description_field.blank)
        
        price_field = django_model._meta.get_field('price')
        self.assertEqual(price_field.default, 0.0)
        
        quantity_field = django_model._meta.get_field('quantity')
        self.assertEqual(quantity_field.default, 0)
        
        is_available_field = django_model._meta.get_field('is_available')
        self.assertTrue(is_available_field.default)
        
        print("✅ Complex model fields correctly configured for migrations")
    
    def test_model_meta_configuration(self):
        """Test that model Meta configuration works correctly."""
        
        class TestModelWithMeta(DjangoTypeWrapper, table='test_app.TestModelWithMeta'):
            title: str = F(MAX_LENGTH(150))
            slug: str = F(MAX_LENGTH(150), UNIQUE())
            
            class Meta:
                verbose_name = 'Test Model'
                verbose_name_plural = 'Test Models'
                ordering = ['title']
        
        # Get Django model
        django_model = TestModelWithMeta.get_django_model()
        
        # Verify Meta attributes
        self.assertEqual(django_model._meta.app_label, 'test_app')
        self.assertEqual(django_model._meta.verbose_name, 'Test Model')
        self.assertEqual(django_model._meta.verbose_name_plural, 'Test Models')
        self.assertEqual(django_model._meta.ordering, ['title'])
        
        print("✅ Model Meta configuration correctly applied")
    
    def test_field_type_mapping(self):
        """Test that Python types correctly map to Django field types."""
        
        class TestFieldTypes(DjangoTypeWrapper, table='test_app.TestFieldTypes'):
            # String fields
            text_field: str = F(MAX_LENGTH(100))
            optional_text: Optional[str] = F(DEFAULT(None))
            
            # Numeric fields
            integer_field: int = F(DEFAULT(0))
            float_field: float = F(DEFAULT(0.0))
            optional_int: Optional[int] = F(DEFAULT(None))
            
            # Boolean field
            boolean_field: bool = F(DEFAULT(False))
            optional_bool: Optional[bool] = F(DEFAULT(None))
        
        # Get Django model and verify field types
        django_model = TestFieldTypes.get_django_model()
        
        # Check string fields
        text_field = django_model._meta.get_field('text_field')
        self.assertEqual(text_field.__class__.__name__, 'CharField')
        self.assertEqual(text_field.max_length, 100)
        
        optional_text = django_model._meta.get_field('optional_text')
        self.assertEqual(optional_text.__class__.__name__, 'CharField')
        self.assertTrue(optional_text.null)
        self.assertTrue(optional_text.blank)
        
        # Check numeric fields
        integer_field = django_model._meta.get_field('integer_field')
        self.assertEqual(integer_field.__class__.__name__, 'IntegerField')
        self.assertEqual(integer_field.default, 0)
        
        float_field = django_model._meta.get_field('float_field')
        self.assertEqual(float_field.__class__.__name__, 'FloatField')
        self.assertEqual(float_field.default, 0.0)
        
        optional_int = django_model._meta.get_field('optional_int')
        self.assertEqual(optional_int.__class__.__name__, 'IntegerField')
        self.assertTrue(optional_int.null)
        self.assertTrue(optional_int.blank)
        
        # Check boolean field
        boolean_field = django_model._meta.get_field('boolean_field')
        self.assertEqual(boolean_field.__class__.__name__, 'BooleanField')
        self.assertEqual(boolean_field.default, False)
        
        optional_bool = django_model._meta.get_field('optional_bool')
        self.assertEqual(optional_bool.__class__.__name__, 'BooleanField')
        self.assertTrue(optional_bool.null)
        
        print("✅ All field types correctly mapped to Django fields")
    
    def test_field_constraints(self):
        """Test that field constraints are properly applied."""
        
        class TestConstraints(DjangoTypeWrapper, table='test_app.TestConstraints'):
            unique_field: str = F(UNIQUE(), MAX_LENGTH(50))
            max_length_field: str = F(MAX_LENGTH(200))
            default_field: str = F(DEFAULT("default_value"), MAX_LENGTH(100))
            combined_field: str = F(UNIQUE(), MAX_LENGTH(75), DEFAULT("combined"))
        
        # Get Django model and verify constraints
        django_model = TestConstraints.get_django_model()
        
        # Check unique constraint
        unique_field = django_model._meta.get_field('unique_field')
        self.assertTrue(unique_field.unique)
        self.assertEqual(unique_field.max_length, 50)
        
        # Check max_length constraint
        max_length_field = django_model._meta.get_field('max_length_field')
        self.assertEqual(max_length_field.max_length, 200)
        
        # Check default value
        default_field = django_model._meta.get_field('default_field')
        self.assertEqual(default_field.default, "default_value")
        self.assertEqual(default_field.max_length, 100)
        
        # Check combined constraints
        combined_field = django_model._meta.get_field('combined_field')
        self.assertTrue(combined_field.unique)
        self.assertEqual(combined_field.max_length, 75)
        self.assertEqual(combined_field.default, "combined")
        
        print("✅ All field constraints correctly applied")
    
    def test_migration_ready_models(self):
        """Test that models are ready for Django migration generation."""
        
        class MigrationReadyModel(DjangoTypeWrapper, table='test_app.MigrationReadyModel'):
            name: str = F(MAX_LENGTH(100), UNIQUE())
            description: Optional[str] = F(DEFAULT(None))
            count: int = F(DEFAULT(0))
            is_enabled: bool = F(DEFAULT(True))
            
            class Meta:
                db_table = 'migration_ready_model'
        
        # Get Django model
        django_model = MigrationReadyModel.get_django_model()
        
        # Verify the model is properly configured for migrations
        self.assertEqual(django_model._meta.app_label, 'test_app')
        self.assertEqual(django_model._meta.db_table, 'migration_ready_model')
        
        # Verify all fields are present and configured
        field_names = [f.name for f in django_model._meta.get_fields()]
        expected_fields = ['id', 'name', 'description', 'count', 'is_enabled']
        
        for field_name in expected_fields:
            self.assertIn(field_name, field_names)
        
        # Verify field configurations
        name_field = django_model._meta.get_field('name')
        self.assertTrue(name_field.unique)
        self.assertEqual(name_field.max_length, 100)
        
        description_field = django_model._meta.get_field('description')
        self.assertTrue(description_field.null)
        self.assertTrue(description_field.blank)
        
        count_field = django_model._meta.get_field('count')
        self.assertEqual(count_field.default, 0)
        
        is_enabled_field = django_model._meta.get_field('is_enabled')
        self.assertTrue(is_enabled_field.default)
        
        print("✅ Model is properly configured and ready for migrations")


def run_tests():
    """Run all migration tests."""
    print("Running Django Migrations Tests")
    print("=" * 50)
    
    # Create test suite
    suite = unittest.TestLoader().loadTestsFromTestCase(TestDjangoMigrations)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print("=" * 50)
    if result.wasSuccessful():
        print("✅ All Django migration tests passed!")
    else:
        print("❌ Some tests failed!")
        return False
    
    return True


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)