#!/usr/bin/env python3
"""
Simple Django Integration Test.

Tests basic Django model operations without complex database setup.
"""

import datetime
import unittest
from typing import Optional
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
from django_type_wrapper.fields import F, DESC, PK, MAX_LENGTH, DEFAULT, UNIQUE, ON_DELETE, VALIDATOR


class TestDjangoSimple(unittest.TestCase):
    """Test basic Django model integration"""
    
    def test_django_model_generation(self):
        """Test that Django models are generated correctly"""
        class SimpleUser(DjangoTypeWrapper, table='testapp.SimpleUser'):
            id: int = F(PK)
            name: str = F(DESC("User name"), MAX_LENGTH(50))
            email: str = F(DESC("User email"), MAX_LENGTH(100))
            age: int = F(DESC("User age"), DEFAULT(0))
            is_active: bool = F(DESC("Active status"), DEFAULT(True))
            bio: Optional[str] = F(DESC("User bio"), MAX_LENGTH(500))
        
        # Test that Django model is generated
        self.assertTrue(SimpleUser.has_django_model())
        
        UserModel = SimpleUser.get_django_model()
        self.assertIsNotNone(UserModel)
        self.assertEqual(UserModel.__name__, 'SimpleUser')
        self.assertEqual(UserModel._meta.app_label, 'testapp')
    
    def test_django_model_fields(self):
        """Test that Django model fields are created correctly"""
        class TestUser(DjangoTypeWrapper, table='testapp.TestUser'):
            id: int = F(PK)
            username: str = F(MAX_LENGTH(50), UNIQUE())
            email: str = F(MAX_LENGTH(100))
            age: int = F(DEFAULT(0))
            is_active: bool = F(DEFAULT(True))
            bio: Optional[str] = F(MAX_LENGTH(500))
        
        UserModel = TestUser.get_django_model()
        
        # Check that fields exist
        field_names = [f.name for f in UserModel._meta.fields]
        expected_fields = ['id', 'username', 'email', 'age', 'is_active', 'bio']
        
        for field_name in expected_fields:
            self.assertIn(field_name, field_names)
        
        # Check field types
        fields = {f.name: f for f in UserModel._meta.fields}
        
        self.assertIsInstance(fields['id'], models.IntegerField)  # PK creates IntegerField, not AutoField
        self.assertIsInstance(fields['username'], models.CharField)
        self.assertIsInstance(fields['email'], models.CharField)
        self.assertIsInstance(fields['age'], models.IntegerField)
        self.assertIsInstance(fields['is_active'], models.BooleanField)
        self.assertIsInstance(fields['bio'], models.CharField)
        
        # Check field properties
        self.assertTrue(fields['id'].primary_key)
        self.assertTrue(fields['username'].unique)
        self.assertEqual(fields['username'].max_length, 50)
        self.assertEqual(fields['email'].max_length, 100)
        self.assertEqual(fields['age'].default, 0)
        self.assertEqual(fields['is_active'].default, True)
        self.assertTrue(fields['bio'].null)
        self.assertTrue(fields['bio'].blank)
    
    def test_django_model_instance_creation(self):
        """Test creating Django model instances"""
        class User(DjangoTypeWrapper, table='testapp.User'):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
            email: str = F(MAX_LENGTH(100))
            age: int = F(DEFAULT(25))
        
        UserModel = User.get_django_model()
        
        # Create instance (without saving to database)
        user = UserModel(
            name="Test User",
            email="test@example.com"
        )
        
        # Check field values
        self.assertEqual(user.name, "Test User")
        self.assertEqual(user.email, "test@example.com")
        self.assertEqual(user.age, 25)  # Default value
        
        # ID should be None until saved
        self.assertIsNone(user.id)
    
    def test_wrapper_to_django_field_mapping(self):
        """Test that wrapper fields map correctly to Django fields"""
        class MappingTest(DjangoTypeWrapper, table='testapp.MappingTest'):
            id: int = F(PK)
            text_field: str = F(MAX_LENGTH(100))
            number_field: int = F(DEFAULT(0))
            flag_field: bool = F(DEFAULT(False))
            optional_field: Optional[str] = F(MAX_LENGTH(200))
            datetime_field: datetime.datetime
        
        Model = MappingTest.get_django_model()
        fields = {f.name: f for f in Model._meta.fields}
        
        # Test type mappings
        self.assertIsInstance(fields['text_field'], models.CharField)
        self.assertIsInstance(fields['number_field'], models.IntegerField)
        self.assertIsInstance(fields['flag_field'], models.BooleanField)
        self.assertIsInstance(fields['optional_field'], models.CharField)
        self.assertIsInstance(fields['datetime_field'], models.DateTimeField)
        
        # Test optional field properties
        self.assertTrue(fields['optional_field'].null)
        self.assertTrue(fields['optional_field'].blank)
        self.assertFalse(fields['text_field'].null)
        self.assertFalse(fields['text_field'].blank)
    
    def test_relationship_fields(self):
        """Test relationship field generation"""
        class Author(DjangoTypeWrapper, table='testapp.Author'):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
        
        class Book(DjangoTypeWrapper, table='testapp.Book'):
            id: int = F(PK)
            title: str = F(MAX_LENGTH(100))
            author: Author = F(ON_DELETE(models.CASCADE))
        
        BookModel = Book.get_django_model()
        AuthorModel = Author.get_django_model()
        
        # Check that relationship field exists
        fields = {f.name: f for f in BookModel._meta.fields}
        self.assertIn('author', fields)
        
        # Check that it's a ForeignKey
        author_field = fields['author']
        self.assertIsInstance(author_field, models.ForeignKey)
        self.assertEqual(author_field.related_model, AuthorModel)
        # Check on_delete through remote_field
        self.assertEqual(author_field.remote_field.on_delete, models.CASCADE)
    
    def test_wrapper_serialization_integration(self):
        """Test that wrapper serialization works with Django model data"""
        class SerializationTest(DjangoTypeWrapper, table='testapp.SerializationTest'):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
            age: int = F(DEFAULT(0))
            is_active: bool = F(DEFAULT(True))
            bio: Optional[str] = F(MAX_LENGTH(200))
        
        # Create wrapper instance
        wrapper = SerializationTest(
            name="Test User",
            age=30,
            bio="Test bio"
        )
        
        # Serialize to dict
        data = wrapper.to_dict()
        
        # Check serialized data
        self.assertEqual(data['name'], "Test User")
        self.assertEqual(data['age'], 30)
        self.assertEqual(data['bio'], "Test bio")
        
        # Create new wrapper from dict
        new_wrapper = SerializationTest.from_dict(data)
        self.assertEqual(new_wrapper.name, "Test User")
        self.assertEqual(new_wrapper.age, 30)
        self.assertEqual(new_wrapper.bio, "Test bio")
    
    def test_field_validation_integration(self):
        """Test that field validation works with Django models"""
        def validate_age(value):
            if value < 0:
                raise ValueError("Age cannot be negative")
        
        class ValidatedUser(DjangoTypeWrapper, table='testapp.ValidatedUser'):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
            age: int = F(VALIDATOR(validate_age))
        
        # Test validation during wrapper deserialization
        valid_data = {'name': 'Valid User', 'age': 25}
        user = ValidatedUser.from_dict(valid_data)
        self.assertEqual(user.age, 25)
        
        # Test validation failure
        invalid_data = {'name': 'Invalid User', 'age': -5}
        with self.assertRaises(ValueError):
            ValidatedUser.from_dict(invalid_data)


def run_all_tests():
    """Run all simple Django integration tests"""
    print("Running Simple Django Integration Tests")
    print("=" * 50)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test class
    tests = loader.loadTestsFromTestCase(TestDjangoSimple)
    suite.addTests(tests)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("=" * 50)
    if result.wasSuccessful():
        print("✅ All simple Django integration tests passed!")
        return True
    else:
        print(f"❌ {len(result.failures)} test(s) failed, {len(result.errors)} error(s)")
        return False


if __name__ == "__main__":
    run_all_tests()