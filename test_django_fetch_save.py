#!/usr/bin/env python3
"""
Simple Django Fetch and Save Tests.

Tests basic Django model operations like create, fetch, update, and delete
using the generated Django models from wrapper classes.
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
from django_type_wrapper.fields import F, DESC, PK, MAX_LENGTH, DEFAULT, UNIQUE


class TestBasicFetchSave(unittest.TestCase):
    """Test basic Django model fetch and save operations"""
    
    @classmethod
    def setUpClass(cls):
        """Set up test wrapper class and Django model"""
        class SimpleUser(DjangoTypeWrapper, table='testapp.SimpleUser'):
            id: int = F(PK)
            name: str = F(DESC("User name"), MAX_LENGTH(50))
            email: str = F(DESC("User email"), MAX_LENGTH(100), UNIQUE())
            age: int = F(DESC("User age"), DEFAULT(0))
            is_active: bool = F(DESC("Active status"), DEFAULT(True))
            bio: Optional[str] = F(DESC("User bio"), MAX_LENGTH(500))
        
        cls.SimpleUser = SimpleUser
        cls.UserModel = SimpleUser.get_django_model()
        
        # Create the table (in-memory SQLite)
        from django.db import connection
        with connection.schema_editor() as schema_editor:
            schema_editor.create_model(cls.UserModel)
    
    def setUp(self):
        """Clear data before each test"""
        # Clear all data before each test to ensure isolation
        self.UserModel.objects.all().delete()
    
    def tearDown(self):
        """Clean up test data after each test"""
        # Clear all data after each test
        self.UserModel.objects.all().delete()
    
    def test_create_and_save_django_model(self):
        """Test creating and saving a Django model instance"""
        # Create using Django ORM
        user = self.UserModel.objects.create(
            name="John Doe",
            email="john@example.com",
            age=30,
            bio="Software developer"
        )
        
        # Verify the instance was created
        self.assertIsNotNone(user.id)
        self.assertEqual(user.name, "John Doe")
        self.assertEqual(user.email, "john@example.com")
        self.assertEqual(user.age, 30)
        self.assertTrue(user.is_active)  # Default value
        self.assertEqual(user.bio, "Software developer")
    
    def test_fetch_django_model_by_id(self):
        """Test fetching Django model by ID"""
        # Create user
        created_user = self.UserModel.objects.create(
            name="Jane Smith",
            email="jane@example.com",
            age=25
        )
        
        # Fetch by ID
        fetched_user = self.UserModel.objects.get(id=created_user.id)
        
        # Verify data
        self.assertEqual(fetched_user.id, created_user.id)
        self.assertEqual(fetched_user.name, "Jane Smith")
        self.assertEqual(fetched_user.email, "jane@example.com")
        self.assertEqual(fetched_user.age, 25)
    
    def test_fetch_django_model_by_field(self):
        """Test fetching Django model by other fields"""
        # Create user
        self.UserModel.objects.create(
            name="Bob Wilson",
            email="bob@example.com",
            age=35
        )
        
        # Fetch by email
        user_by_email = self.UserModel.objects.get(email="bob@example.com")
        self.assertEqual(user_by_email.name, "Bob Wilson")
        
        # Fetch by name
        user_by_name = self.UserModel.objects.get(name="Bob Wilson")
        self.assertEqual(user_by_name.email, "bob@example.com")
    
    def test_update_django_model(self):
        """Test updating Django model instances"""
        # Create user
        user = self.UserModel.objects.create(
            name="Alice Brown",
            email="alice_update@example.com",
            age=28
        )
        
        # Update fields
        user.age = 29
        user.bio = "Updated bio"
        user.save()
        
        # Fetch updated user
        updated_user = self.UserModel.objects.get(id=user.id)
        self.assertEqual(updated_user.age, 29)
        self.assertEqual(updated_user.bio, "Updated bio")
        self.assertEqual(updated_user.name, "Alice Brown")  # Unchanged
    
    def test_delete_django_model(self):
        """Test deleting Django model instances"""
        # Create user
        user = self.UserModel.objects.create(
            name="Charlie Davis",
            email="charlie_delete@example.com",
            age=40
        )
        
        user_id = user.id
        
        # Verify user was created with an ID
        self.assertIsNotNone(user_id)
        
        # Delete user
        user.delete()
        
        # Verify deletion
        with self.assertRaises(self.UserModel.DoesNotExist):
            self.UserModel.objects.get(id=user_id)
    
    def test_filter_operations(self):
        """Test Django ORM filter operations"""
        # Create multiple users
        self.UserModel.objects.create(name="User1", email="filter_user1@example.com", age=20, is_active=True)
        self.UserModel.objects.create(name="User2", email="filter_user2@example.com", age=30, is_active=False)
        self.UserModel.objects.create(name="User3", email="filter_user3@example.com", age=40, is_active=True)
        
        # Filter by is_active
        active_users = self.UserModel.objects.filter(is_active=True)
        self.assertEqual(active_users.count(), 2)
        
        # Filter by age range
        young_users = self.UserModel.objects.filter(age__lt=35)
        self.assertEqual(young_users.count(), 2)
        
        # Filter by name contains
        user_with_1 = self.UserModel.objects.filter(name__contains="1")
        self.assertEqual(user_with_1.count(), 1)
        self.assertEqual(user_with_1.first().name, "User1")
    
    def test_wrapper_to_django_conversion(self):
        """Test converting wrapper instance to Django model"""
        # Create wrapper instance
        wrapper_user = self.SimpleUser(
            name="Wrapper User",
            email="wrapper_convert@example.com",
            age=25,
            bio="Created from wrapper"
        )
        
        # Convert to dict and create Django model
        user_data = wrapper_user.to_dict()
        
        # Remove None values and id (auto-generated)
        clean_data = {k: v for k, v in user_data.items() if v is not None and k != 'id'}
        
        django_user = self.UserModel.objects.create(**clean_data)
        
        # Verify data
        self.assertEqual(django_user.name, "Wrapper User")
        self.assertEqual(django_user.email, "wrapper_convert@example.com")
        self.assertEqual(django_user.age, 25)
        self.assertEqual(django_user.bio, "Created from wrapper")
    
    def test_django_to_wrapper_conversion(self):
        """Test converting Django model to wrapper instance"""
        # Create Django model
        django_user = self.UserModel.objects.create(
            name="Django User",
            email="django_convert@example.com",
            age=35,
            bio="Created from Django"
        )
        
        # Convert to wrapper
        user_data = {
            'id': django_user.id,
            'name': django_user.name,
            'email': django_user.email,
            'age': django_user.age,
            'is_active': django_user.is_active,
            'bio': django_user.bio
        }
        
        wrapper_user = self.SimpleUser.from_dict(user_data)
        
        # Verify data
        self.assertEqual(wrapper_user.id, django_user.id)
        self.assertEqual(wrapper_user.name, "Django User")
        self.assertEqual(wrapper_user.email, "django_convert@example.com")
        self.assertEqual(wrapper_user.age, 35)
        self.assertEqual(wrapper_user.bio, "Created from Django")
    
    def test_optional_field_handling(self):
        """Test handling of optional fields in Django models"""
        # Create user without optional bio
        user1 = self.UserModel.objects.create(
            name="No Bio User",
            email="nobio_optional@example.com",
            age=25
        )
        
        self.assertIsNone(user1.bio)
        
        # Create user with optional bio
        user2 = self.UserModel.objects.create(
            name="Bio User",
            email="bio_optional@example.com",
            age=30,
            bio="I have a bio"
        )
        
        self.assertEqual(user2.bio, "I have a bio")
        
        # Test filtering on optional fields
        users_with_bio = self.UserModel.objects.filter(bio__isnull=False)
        self.assertEqual(users_with_bio.count(), 1)
        
        users_without_bio = self.UserModel.objects.filter(bio__isnull=True)
        self.assertEqual(users_without_bio.count(), 1)
    
    def test_default_values(self):
        """Test default values in Django models"""
        # Create user without specifying default fields
        user = self.UserModel.objects.create(
            name="Default User",
            email="default_values@example.com"
            # age and is_active should use defaults
        )
        
        # Verify defaults
        self.assertEqual(user.age, 0)  # DEFAULT(0)
        self.assertTrue(user.is_active)  # DEFAULT(True)
    
    def test_unique_constraint(self):
        """Test unique constraint enforcement"""
        # Create first user
        self.UserModel.objects.create(
            name="First User",
            email="unique_constraint@example.com",
            age=25
        )
        
        # Try to create second user with same email (should fail)
        with self.assertRaises(Exception):  # IntegrityError
            self.UserModel.objects.create(
                name="Second User",
                email="unique_constraint@example.com",  # Duplicate email
                age=30
            )


def run_all_tests():
    """Run all basic fetch and save tests"""
    print("Running Basic Django Fetch and Save Tests")
    print("=" * 50)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test class
    tests = loader.loadTestsFromTestCase(TestBasicFetchSave)
    suite.addTests(tests)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("=" * 50)
    if result.wasSuccessful():
        print("✅ All basic fetch and save tests passed!")
        return True
    else:
        print(f"❌ {len(result.failures)} test(s) failed, {len(result.errors)} error(s)")
        return False


if __name__ == "__main__":
    run_all_tests()