#!/usr/bin/env python3
"""
Django ORM Integration Tests for Django Type Wrapper.

Tests Django model fetch and save operations, ORM compatibility,
and integration between wrapper classes and Django models.
"""

import datetime
import uuid
import unittest
from typing import Optional, List
from django.db import models
from django.test import TestCase, TransactionTestCase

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

from django.core.management import execute_from_command_line
from django.db import connection

from django_type_wrapper import DjangoTypeWrapper
from django_type_wrapper.fields import F, DESC, PK, INDEX, MAX_LENGTH, DEFAULT, UNIQUE, ON_DELETE, RELATED_NAME


class TestDjangoORMIntegration(TransactionTestCase):
    """Test Django ORM integration with wrapper classes"""
    
    def setUp(self):
        """Set up test models and create database tables"""
        # Define wrapper classes
        class User(DjangoTypeWrapper, table='testapp.User'):
            id: int = F(PK)
            username: str = F(DESC("User's login name"), MAX_LENGTH(50), UNIQUE())
            email: str = F(DESC("User's email"), MAX_LENGTH(100))
            first_name: str = F(DESC("First name"), MAX_LENGTH(50))
            last_name: str = F(DESC("Last name"), MAX_LENGTH(50))
            is_active: bool = F(DESC("Account status"), DEFAULT(True))
            created_at: datetime.datetime = F(DESC("Creation time"))
        
        class Tag(DjangoTypeWrapper, table='testapp.Tag'):
            id: int = F(PK)
            name: str = F(DESC("Tag name"), MAX_LENGTH(50), UNIQUE())
            description: Optional[str] = F(DESC("Tag description"), MAX_LENGTH(200))
        
        class Post(DjangoTypeWrapper, table='testapp.Post'):
            id: int = F(PK)
            title: str = F(DESC("Post title"), MAX_LENGTH(200))
            content: str = F(DESC("Post content"))
            author: User = F(DESC("Post author"), ON_DELETE(models.CASCADE), RELATED_NAME("posts"))
            tags: List[Tag] = F(DESC("Post tags"), RELATED_NAME("posts"))
            created_at: datetime.datetime = F(DESC("Creation time"))
            is_published: bool = F(DESC("Publication status"), DEFAULT(False))
        
        self.User = User
        self.Tag = Tag
        self.Post = Post
        
        # Get Django models
        self.UserModel = User.get_django_model()
        self.TagModel = Tag.get_django_model()
        self.PostModel = Post.get_django_model()
        
        # Create database tables
        with connection.schema_editor() as schema_editor:
            schema_editor.create_model(self.UserModel)
            schema_editor.create_model(self.TagModel)
            schema_editor.create_model(self.PostModel)
    
    def tearDown(self):
        """Clean up database tables"""
        with connection.schema_editor() as schema_editor:
            schema_editor.delete_model(self.PostModel)
            schema_editor.delete_model(self.TagModel)
            schema_editor.delete_model(self.UserModel)    
    
def test_django_model_creation_and_save(self):
        """Test creating and saving Django model instances"""
        # Create user using Django ORM
        user = self.UserModel.objects.create(
            username="testuser",
            email="test@example.com",
            first_name="Test",
            last_name="User",
            created_at=datetime.datetime.now()
        )
        
        self.assertIsNotNone(user.id)
        self.assertEqual(user.username, "testuser")
        self.assertEqual(user.email, "test@example.com")
        self.assertTrue(user.is_active)  # Default value
        
        # Verify it was saved to database
        saved_user = self.UserModel.objects.get(id=user.id)
        self.assertEqual(saved_user.username, "testuser")
        self.assertEqual(saved_user.email, "test@example.com")
    
    def test_django_model_fetch_operations(self):
        """Test various Django ORM fetch operations"""
        # Create test data
        user1 = self.UserModel.objects.create(
            username="user1",
            email="user1@example.com",
            first_name="User",
            last_name="One",
            created_at=datetime.datetime.now()
        )
        
        user2 = self.UserModel.objects.create(
            username="user2",
            email="user2@example.com",
            first_name="User",
            last_name="Two",
            is_active=False,
            created_at=datetime.datetime.now()
        )
        
        # Test get operation
        fetched_user = self.UserModel.objects.get(username="user1")
        self.assertEqual(fetched_user.id, user1.id)
        self.assertEqual(fetched_user.email, "user1@example.com")
        
        # Test filter operations
        active_users = self.UserModel.objects.filter(is_active=True)
        self.assertEqual(active_users.count(), 1)
        self.assertEqual(active_users.first().username, "user1")
        
        inactive_users = self.UserModel.objects.filter(is_active=False)
        self.assertEqual(inactive_users.count(), 1)
        self.assertEqual(inactive_users.first().username, "user2")
        
        # Test all operation
        all_users = self.UserModel.objects.all()
        self.assertEqual(all_users.count(), 2)
        
        # Test ordering
        ordered_users = self.UserModel.objects.order_by('username')
        usernames = [u.username for u in ordered_users]
        self.assertEqual(usernames, ["user1", "user2"])
    
    def test_django_model_update_operations(self):
        """Test Django ORM update operations"""
        # Create user
        user = self.UserModel.objects.create(
            username="updateuser",
            email="update@example.com",
            first_name="Update",
            last_name="User",
            created_at=datetime.datetime.now()
        )
        
        # Update single field
        user.email = "newemail@example.com"
        user.save()
        
        # Verify update
        updated_user = self.UserModel.objects.get(id=user.id)
        self.assertEqual(updated_user.email, "newemail@example.com")
        
        # Bulk update
        self.UserModel.objects.filter(username="updateuser").update(is_active=False)
        
        # Verify bulk update
        updated_user = self.UserModel.objects.get(id=user.id)
        self.assertFalse(updated_user.is_active)
    
    def test_django_model_delete_operations(self):
        """Test Django ORM delete operations"""
        # Create users
        user1 = self.UserModel.objects.create(
            username="deleteuser1",
            email="delete1@example.com",
            first_name="Delete",
            last_name="User1",
            created_at=datetime.datetime.now()
        )
        
        user2 = self.UserModel.objects.create(
            username="deleteuser2",
            email="delete2@example.com",
            first_name="Delete",
            last_name="User2",
            created_at=datetime.datetime.now()
        )
        
        # Delete single instance
        user1.delete()
        
        # Verify deletion
        with self.assertRaises(self.UserModel.DoesNotExist):
            self.UserModel.objects.get(id=user1.id)
        
        # Verify other user still exists
        remaining_user = self.UserModel.objects.get(id=user2.id)
        self.assertEqual(remaining_user.username, "deleteuser2")
        
        # Bulk delete
        self.UserModel.objects.filter(username__startswith="delete").delete()
        
        # Verify bulk deletion
        remaining_users = self.UserModel.objects.filter(username__startswith="delete")
        self.assertEqual(remaining_users.count(), 0)    
   
 def test_foreign_key_relationships(self):
        """Test foreign key relationships in Django ORM"""
        # Create user
        user = self.UserModel.objects.create(
            username="author",
            email="author@example.com",
            first_name="Author",
            last_name="User",
            created_at=datetime.datetime.now()
        )
        
        # Create post with foreign key
        post = self.PostModel.objects.create(
            title="Test Post",
            content="This is a test post content",
            author=user,
            created_at=datetime.datetime.now()
        )
        
        # Test forward relationship
        self.assertEqual(post.author.id, user.id)
        self.assertEqual(post.author.username, "author")
        
        # Test reverse relationship
        user_posts = user.posts.all()
        self.assertEqual(user_posts.count(), 1)
        self.assertEqual(user_posts.first().title, "Test Post")
        
        # Test select_related for performance
        post_with_author = self.PostModel.objects.select_related('author').get(id=post.id)
        self.assertEqual(post_with_author.author.username, "author")
    
    def test_many_to_many_relationships(self):
        """Test many-to-many relationships in Django ORM"""
        # Create user and post
        user = self.UserModel.objects.create(
            username="blogger",
            email="blogger@example.com",
            first_name="Blog",
            last_name="User",
            created_at=datetime.datetime.now()
        )
        
        post = self.PostModel.objects.create(
            title="Tagged Post",
            content="This post has tags",
            author=user,
            created_at=datetime.datetime.now()
        )
        
        # Create tags
        tag1 = self.TagModel.objects.create(name="python", description="Python programming")
        tag2 = self.TagModel.objects.create(name="django", description="Django framework")
        tag3 = self.TagModel.objects.create(name="web")  # No description (optional field)
        
        # Add tags to post
        post.tags.add(tag1, tag2, tag3)
        
        # Test forward many-to-many
        post_tags = post.tags.all()
        self.assertEqual(post_tags.count(), 3)
        tag_names = [tag.name for tag in post_tags]
        self.assertIn("python", tag_names)
        self.assertIn("django", tag_names)
        self.assertIn("web", tag_names)
        
        # Test reverse many-to-many
        python_posts = tag1.posts.all()
        self.assertEqual(python_posts.count(), 1)
        self.assertEqual(python_posts.first().title, "Tagged Post")
        
        # Test removing tags
        post.tags.remove(tag3)
        remaining_tags = post.tags.all()
        self.assertEqual(remaining_tags.count(), 2)
        
        # Test clear all tags
        post.tags.clear()
        self.assertEqual(post.tags.count(), 0)
    
    def test_optional_fields_with_orm(self):
        """Test optional fields behavior in Django ORM"""
        # Create tag without optional description
        tag1 = self.TagModel.objects.create(name="minimal")
        self.assertIsNone(tag1.description)
        
        # Create tag with optional description
        tag2 = self.TagModel.objects.create(name="detailed", description="A detailed tag")
        self.assertEqual(tag2.description, "A detailed tag")
        
        # Test filtering on optional fields
        tags_with_desc = self.TagModel.objects.filter(description__isnull=False)
        self.assertEqual(tags_with_desc.count(), 1)
        self.assertEqual(tags_with_desc.first().name, "detailed")
        
        tags_without_desc = self.TagModel.objects.filter(description__isnull=True)
        self.assertEqual(tags_without_desc.count(), 1)
        self.assertEqual(tags_without_desc.first().name, "minimal")
    
    def test_unique_constraints_with_orm(self):
        """Test unique constraints in Django ORM"""
        # Create user
        user1 = self.UserModel.objects.create(
            username="unique_user",
            email="unique@example.com",
            first_name="Unique",
            last_name="User",
            created_at=datetime.datetime.now()
        )
        
        # Try to create another user with same username (should fail)
        with self.assertRaises(Exception):  # IntegrityError
            self.UserModel.objects.create(
                username="unique_user",  # Duplicate username
                email="different@example.com",
                first_name="Different",
                last_name="User",
                created_at=datetime.datetime.now()
            )
        
        # Create tag
        tag1 = self.TagModel.objects.create(name="unique_tag")
        
        # Try to create another tag with same name (should fail)
        with self.assertRaises(Exception):  # IntegrityError
            self.TagModel.objects.create(name="unique_tag")  # Duplicate name    

    def test_wrapper_to_django_model_conversion(self):
        """Test converting wrapper instances to Django model instances"""
        # Create wrapper instance
        user_wrapper = self.User(
            username="wrapper_user",
            email="wrapper@example.com",
            first_name="Wrapper",
            last_name="User",
            created_at=datetime.datetime.now()
        )
        
        # Convert to Django model data
        user_data = user_wrapper.to_dict()
        
        # Create Django model instance from wrapper data
        django_user = self.UserModel(**user_data)
        django_user.save()
        
        # Verify the data
        self.assertEqual(django_user.username, "wrapper_user")
        self.assertEqual(django_user.email, "wrapper@example.com")
        self.assertEqual(django_user.first_name, "Wrapper")
        self.assertEqual(django_user.last_name, "User")
        
        # Verify it's in the database
        saved_user = self.UserModel.objects.get(username="wrapper_user")
        self.assertEqual(saved_user.email, "wrapper@example.com")
    
    def test_django_model_to_wrapper_conversion(self):
        """Test converting Django model instances to wrapper instances"""
        # Create Django model instance
        django_user = self.UserModel.objects.create(
            username="django_user",
            email="django@example.com",
            first_name="Django",
            last_name="User",
            created_at=datetime.datetime.now()
        )
        
        # Convert to wrapper instance
        user_data = {
            'id': django_user.id,
            'username': django_user.username,
            'email': django_user.email,
            'first_name': django_user.first_name,
            'last_name': django_user.last_name,
            'is_active': django_user.is_active,
            'created_at': django_user.created_at.isoformat()
        }
        
        wrapper_user = self.User.from_dict(user_data)
        
        # Verify the data
        self.assertEqual(wrapper_user.id, django_user.id)
        self.assertEqual(wrapper_user.username, "django_user")
        self.assertEqual(wrapper_user.email, "django@example.com")
        self.assertEqual(wrapper_user.first_name, "Django")
        self.assertEqual(wrapper_user.last_name, "User")
        self.assertEqual(wrapper_user.is_active, django_user.is_active)
    
    def test_complex_queries_with_relationships(self):
        """Test complex Django ORM queries with relationships"""
        # Create test data
        author1 = self.UserModel.objects.create(
            username="author1",
            email="author1@example.com",
            first_name="Author",
            last_name="One",
            created_at=datetime.datetime.now()
        )
        
        author2 = self.UserModel.objects.create(
            username="author2",
            email="author2@example.com",
            first_name="Author",
            last_name="Two",
            created_at=datetime.datetime.now()
        )
        
        # Create tags
        python_tag = self.TagModel.objects.create(name="python")
        django_tag = self.TagModel.objects.create(name="django")
        web_tag = self.TagModel.objects.create(name="web")
        
        # Create posts
        post1 = self.PostModel.objects.create(
            title="Python Basics",
            content="Learn Python programming",
            author=author1,
            created_at=datetime.datetime.now(),
            is_published=True
        )
        post1.tags.add(python_tag)
        
        post2 = self.PostModel.objects.create(
            title="Django Tutorial",
            content="Learn Django framework",
            author=author1,
            created_at=datetime.datetime.now(),
            is_published=True
        )
        post2.tags.add(python_tag, django_tag, web_tag)
        
        post3 = self.PostModel.objects.create(
            title="Draft Post",
            content="This is a draft",
            author=author2,
            created_at=datetime.datetime.now(),
            is_published=False
        )
        
        # Test complex queries
        
        # Posts by specific author
        author1_posts = self.PostModel.objects.filter(author=author1)
        self.assertEqual(author1_posts.count(), 2)
        
        # Published posts only
        published_posts = self.PostModel.objects.filter(is_published=True)
        self.assertEqual(published_posts.count(), 2)
        
        # Posts with specific tag
        python_posts = self.PostModel.objects.filter(tags__name="python")
        self.assertEqual(python_posts.count(), 2)
        
        # Posts with multiple tags
        django_web_posts = self.PostModel.objects.filter(
            tags__name="django"
        ).filter(
            tags__name="web"
        ).distinct()
        self.assertEqual(django_web_posts.count(), 1)
        self.assertEqual(django_web_posts.first().title, "Django Tutorial")
        
        # Authors with published posts
        authors_with_published = self.UserModel.objects.filter(
            posts__is_published=True
        ).distinct()
        self.assertEqual(authors_with_published.count(), 1)
        self.assertEqual(authors_with_published.first().username, "author1")
        
        # Count posts per author
        from django.db.models import Count
        authors_with_counts = self.UserModel.objects.annotate(
            post_count=Count('posts')
        ).order_by('-post_count')
        
        self.assertEqual(authors_with_counts[0].post_count, 2)  # author1
        self.assertEqual(authors_with_counts[1].post_count, 1)  # author2    
   
 def test_django_model_validation(self):
        """Test Django model field validation"""
        # Test max_length validation
        with self.assertRaises(Exception):  # ValidationError or DataError
            long_username = "x" * 100  # Exceeds MAX_LENGTH(50)
            user = self.UserModel(
                username=long_username,
                email="test@example.com",
                first_name="Test",
                last_name="User",
                created_at=datetime.datetime.now()
            )
            user.full_clean()  # Trigger validation
        
        # Test required field validation
        with self.assertRaises(Exception):  # ValidationError
            user = self.UserModel(
                # Missing required username
                email="test@example.com",
                first_name="Test",
                last_name="User",
                created_at=datetime.datetime.now()
            )
            user.full_clean()  # Trigger validation
    
    def test_default_values_in_django_model(self):
        """Test that default values work correctly in Django models"""
        # Create user without specifying is_active (should use default)
        user = self.UserModel.objects.create(
            username="default_user",
            email="default@example.com",
            first_name="Default",
            last_name="User",
            created_at=datetime.datetime.now()
        )
        
        # Should have default value
        self.assertTrue(user.is_active)
        
        # Create post without specifying is_published (should use default)
        post = self.PostModel.objects.create(
            title="Default Post",
            content="This post uses default values",
            author=user,
            created_at=datetime.datetime.now()
        )
        
        # Should have default value
        self.assertFalse(post.is_published)
    
    def test_database_indexes(self):
        """Test that database indexes are created correctly"""
        # This test verifies that INDEX attributes create actual database indexes
        # We can check this by examining the database schema
        
        with connection.cursor() as cursor:
            # Get table info for User model
            table_name = self.UserModel._meta.db_table
            
            # Check if indexes exist (SQLite specific)
            cursor.execute(f"PRAGMA index_list({table_name})")
            indexes = cursor.fetchall()
            
            # Should have indexes for username (UNIQUE creates an index)
            index_names = [index[1] for index in indexes]
            
            # At minimum, should have unique constraint indexes
            self.assertTrue(len(index_names) > 0)
    
    def test_cascade_deletion(self):
        """Test ON_DELETE cascade behavior"""
        # Create user and post
        user = self.UserModel.objects.create(
            username="cascade_user",
            email="cascade@example.com",
            first_name="Cascade",
            last_name="User",
            created_at=datetime.datetime.now()
        )
        
        post = self.PostModel.objects.create(
            title="Cascade Post",
            content="This post will be deleted when user is deleted",
            author=user,
            created_at=datetime.datetime.now()
        )
        
        post_id = post.id
        
        # Delete user (should cascade to post)
        user.delete()
        
        # Post should be deleted due to CASCADE
        with self.assertRaises(self.PostModel.DoesNotExist):
            self.PostModel.objects.get(id=post_id)


def run_all_tests():
    """Run all Django ORM integration tests"""
    print("Running Django ORM Integration Tests")
    print("=" * 50)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test class
    tests = loader.loadTestsFromTestCase(TestDjangoORMIntegration)
    suite.addTests(tests)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("=" * 50)
    if result.wasSuccessful():
        print("✅ All Django ORM integration tests passed!")
        return True
    else:
        print(f"❌ {len(result.failures)} test(s) failed, {len(result.errors)} error(s)")
        return False


if __name__ == "__main__":
    run_all_tests()