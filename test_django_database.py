#!/usr/bin/env python3
"""
Django Database Operations Test.

Tests actual database operations with proper transaction handling.
"""

import datetime
import unittest
from typing import Optional
from django.db import models, transaction
from django.test import TransactionTestCase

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

from django.core.management import call_command
from django.db import connection

from django_type_wrapper import DjangoTypeWrapper
from django_type_wrapper.fields import F, DESC, PK, MAX_LENGTH, DEFAULT, UNIQUE


class TestDjangoDatabase(TransactionTestCase):
    """Test Django database operations with proper setup"""
    
    @classmethod
    def setUpClass(cls):
        """Set up test models"""
        super().setUpClass()
        
        class TestUser(DjangoTypeWrapper, table='testapp.TestUser'):
            id: int = F(PK)
            username: str = F(DESC("Username"), MAX_LENGTH(50), UNIQUE())
            email: str = F(DESC("Email"), MAX_LENGTH(100))
            age: int = F(DESC("Age"), DEFAULT(0))
            is_active: bool = F(DESC("Active"), DEFAULT(True))
            bio: Optional[str] = F(DESC("Bio"), MAX_LENGTH(500))
        
        cls.TestUser = TestUser
        cls.UserModel = TestUser.get_django_model()
        
        # Create the table
        with connection.schema_editor() as schema_editor:
            schema_editor.create_model(cls.UserModel)
    
    def setUp(self):
        """Clear data before each test"""
        self.UserModel.objects.all().delete()
    
    def test_create_and_retrieve(self):
        """Test creating and retrieving records"""
        # Create a user
        user = self.UserModel.objects.create(
            username="testuser",
            email="test@example.com",
            age=25,
            bio="Test bio"
        )
        
        # Verify it was created with an ID
        self.assertIsNotNone(user.id)
        self.assertEqual(user.username, "testuser")
        self.assertEqual(user.email, "test@example.com")
        self.assertEqual(user.age, 25)
        self.assertTrue(user.is_active)  # Default value
        self.assertEqual(user.bio, "Test bio")
        
        # Retrieve by ID
        retrieved_user = self.UserModel.objects.get(id=user.id)
        self.assertEqual(retrieved_user.username, "testuser")
        self.assertEqual(retrieved_user.email, "test@example.com")
        
        # Retrieve by username
        user_by_username = self.UserModel.objects.get(username="testuser")
        self.assertEqual(user_by_username.id, user.id)
    
    def test_update_record(self):
        """Test updating records"""
        # Create user
        user = self.UserModel.objects.create(
            username="updateuser",
            email="update@example.com",
            age=30
        )
        
        original_id = user.id
        
        # Update the user
        user.age = 31
        user.bio = "Updated bio"
        user.save()
        
        # Verify update
        updated_user = self.UserModel.objects.get(id=original_id)
        self.assertEqual(updated_user.age, 31)
        self.assertEqual(updated_user.bio, "Updated bio")
        self.assertEqual(updated_user.username, "updateuser")  # Unchanged
    
    def test_delete_record(self):
        """Test deleting records"""
        # Create user
        user = self.UserModel.objects.create(
            username="deleteuser",
            email="delete@example.com"
        )
        
        user_id = user.id
        
        # Delete user
        user.delete()
        
        # Verify deletion
        with self.assertRaises(self.UserModel.DoesNotExist):
            self.UserModel.objects.get(id=user_id)
    
    def test_filter_operations(self):
        """Test filtering operations"""
        # Create multiple users
        self.UserModel.objects.create(username="user1", email="user1@example.com", age=20, is_active=True)
        self.UserModel.objects.create(username="user2", email="user2@example.com", age=30, is_active=False)
        self.UserModel.objects.create(username="user3", email="user3@example.com", age=40, is_active=True)
        
        # Test various filters
        active_users = self.UserModel.objects.filter(is_active=True)
        self.assertEqual(active_users.count(), 2)
        
        young_users = self.UserModel.objects.filter(age__lt=35)
        self.assertEqual(young_users.count(), 2)
        
        specific_user = self.UserModel.objects.filter(username="user2").first()
        self.assertIsNotNone(specific_user)
        self.assertEqual(specific_user.age, 30)
    
    def test_unique_constraint(self):
        """Test unique constraint enforcement"""
        # Create first user
        self.UserModel.objects.create(
            username="uniqueuser",
            email="unique@example.com"
        )
        
        # Try to create second user with same username (should fail)
        from django.db import IntegrityError
        with self.assertRaises(IntegrityError):
            self.UserModel.objects.create(
                username="uniqueuser",  # Duplicate username
                email="different@example.com"
            )
    
    def test_default_values(self):
        """Test default values work correctly"""
        # Create user without specifying defaults
        user = self.UserModel.objects.create(
            username="defaultuser",
            email="default@example.com"
        )
        
        # Check defaults were applied
        self.assertEqual(user.age, 0)
        self.assertTrue(user.is_active)
    
    def test_optional_fields(self):
        """Test optional field handling"""
        # Create user without optional bio
        user1 = self.UserModel.objects.create(
            username="nobio",
            email="nobio@example.com"
        )
        self.assertIsNone(user1.bio)
        
        # Create user with bio
        user2 = self.UserModel.objects.create(
            username="withbio",
            email="withbio@example.com",
            bio="I have a bio"
        )
        self.assertEqual(user2.bio, "I have a bio")
        
        # Filter by bio presence
        users_with_bio = self.UserModel.objects.filter(bio__isnull=False)
        self.assertEqual(users_with_bio.count(), 1)
        
        users_without_bio = self.UserModel.objects.filter(bio__isnull=True)
        self.assertEqual(users_without_bio.count(), 1)
    
    def test_wrapper_django_integration(self):
        """Test integration between wrapper and Django model"""
        # Create wrapper instance
        wrapper_user = self.TestUser(
            username="wrapperuser",
            email="wrapper@example.com",
            age=35,
            bio="From wrapper"
        )
        
        # Convert to dict and create Django model
        user_data = wrapper_user.to_dict()
        
        # Filter out None values and id for creation
        create_data = {k: v for k, v in user_data.items() if v is not None and k != 'id'}
        
        django_user = self.UserModel.objects.create(**create_data)
        
        # Verify data
        self.assertEqual(django_user.username, "wrapperuser")
        self.assertEqual(django_user.email, "wrapper@example.com")
        self.assertEqual(django_user.age, 35)
        self.assertEqual(django_user.bio, "From wrapper")
        
        # Convert Django model back to wrapper
        django_data = {
            'id': django_user.id,
            'username': django_user.username,
            'email': django_user.email,
            'age': django_user.age,
            'is_active': django_user.is_active,
            'bio': django_user.bio
        }
        
        new_wrapper = self.TestUser.from_dict(django_data)
        self.assertEqual(new_wrapper.username, "wrapperuser")
        self.assertEqual(new_wrapper.age, 35)


def run_all_tests():
    """Run all database operation tests"""
    print("Running Django Database Operation Tests")
    print("=" * 50)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test class
    tests = loader.loadTestsFromTestCase(TestDjangoDatabase)
    suite.addTests(tests)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("=" * 50)
    if result.wasSuccessful():
        print("✅ All Django database operation tests passed!")
        return True
    else:
        print(f"❌ {len(result.failures)} test(s) failed, {len(result.errors)} error(s)")
        return False


if __name__ == "__main__":
    run_all_tests()