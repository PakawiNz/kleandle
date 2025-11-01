#!/usr/bin/env python3
"""
Integration test for Django Type Wrapper system.

Tests complete wrapper class definitions, inheritance, relationships,
and serialization/deserialization workflows.
"""

import datetime
import uuid
from typing import Optional, List
from django.db import models

# Import the Django Type Wrapper system
from django_type_wrapper import (
    DjangoTypeWrapper, F, DESC, ON_DELETE, RELATED_NAME, 
    PK, INDEX, MAX_LENGTH, DEFAULT
)


def test_basic_wrapper_class():
    """Test basic wrapper class definition and Django model generation"""
    print("Testing basic wrapper class...")
    
    class User(DjangoTypeWrapper, table='testapp.User'):
        id: int = F(PK)
        username: str = F(DESC("User's login name"), INDEX, MAX_LENGTH(50))
        email: str = F(DESC("User's email address"), MAX_LENGTH(100))
        is_active: bool = F(DESC("Account status"), DEFAULT(True))
        created_at: datetime.datetime = F(DESC("Creation time"))
        profile_data: Optional[dict] = F(DESC("Additional profile information"))
    
    # Test Django model generation
    assert User.has_django_model(), "Django model should be generated"
    django_model = User.get_django_model()
    assert django_model.__name__ == 'User', f"Expected 'User', got {django_model.__name__}"
    
    # Test field definitions
    field_names = User.get_field_names()
    expected_fields = ['id', 'username', 'email', 'is_active', 'created_at', 'profile_data']
    assert all(field in field_names for field in expected_fields), f"Missing fields: {set(expected_fields) - set(field_names)}"
    
    print("✓ Basic wrapper class test passed")


def test_inheritance():
    """Test inheritance scenarios with BaseModel pattern"""
    print("Testing inheritance...")
    
    class BaseModel(DjangoTypeWrapper):
        id: int = F(PK)
        created_at: datetime.datetime = F(DESC("Creation time"))
        updated_at: datetime.datetime = F(DESC("Last update time"))
    
    class User(BaseModel, table='testapp.User'):
        username: str = F(DESC("User's login name"), INDEX, MAX_LENGTH(50))
        email: str = F(DESC("User's email address"), MAX_LENGTH(100))
    
    # Test field inheritance
    field_names = User.get_field_names()
    expected_fields = ['id', 'created_at', 'updated_at', 'username', 'email']
    assert all(field in field_names for field in expected_fields), f"Missing inherited fields: {set(expected_fields) - set(field_names)}"
    
    # Test field order (parent fields should come first)
    field_list = list(User._field_definitions.keys())
    parent_fields = ['id', 'created_at', 'updated_at']
    child_fields = ['username', 'email']
    
    # Find positions of parent and child fields
    parent_positions = [field_list.index(f) for f in parent_fields if f in field_list]
    child_positions = [field_list.index(f) for f in child_fields if f in field_list]
    
    # Parent fields should come before child fields
    assert max(parent_positions) < min(child_positions), "Parent fields should come before child fields"
    
    print("✓ Inheritance test passed")


def test_relationships():
    """Test foreign key and many-to-many relationships"""
    print("Testing relationships...")
    
    class BaseModel(DjangoTypeWrapper):
        id: int = F(PK)
        created_at: datetime.datetime = F(DESC("Creation time"))
    
    class User(BaseModel, table='testapp.User'):
        username: str = F(DESC("User's login name"), MAX_LENGTH(50))
        email: str = F(DESC("User's email address"), MAX_LENGTH(100))
    
    class Tag(BaseModel, table='testapp.Tag'):
        name: str = F(DESC("Tag name"), INDEX, MAX_LENGTH(50))
    
    class Post(BaseModel, table='testapp.Post'):
        title: str = F(DESC("Post title"), MAX_LENGTH(200))
        content: str = F(DESC("Post content"))
        author: User = F(DESC("Post author"), ON_DELETE(models.CASCADE), RELATED_NAME("posts"))
        tags: List[Tag] = F(DESC("Post tags"), RELATED_NAME("posts"))
    
    # Test relationship field detection
    author_field = Post.get_field_definition('author')
    assert author_field.is_relationship, "Author field should be detected as relationship"
    assert author_field.related_model == User, f"Expected User, got {author_field.related_model}"
    
    tags_field = Post.get_field_definition('tags')
    assert tags_field.is_relationship, "Tags field should be detected as relationship"
    assert tags_field.related_model == Tag, f"Expected Tag, got {tags_field.related_model}"
    
    # Test Django model generation with relationships
    post_model = Post.get_django_model()
    assert hasattr(post_model, 'author'), "Post model should have author field"
    assert hasattr(post_model, 'tags'), "Post model should have tags field"
    
    print("✓ Relationships test passed")


def test_serialization():
    """Test serialization and deserialization workflows"""
    print("Testing serialization...")
    
    class User(DjangoTypeWrapper, table='testapp.User'):
        id: int = F(PK)
        username: str = F(DESC("User's login name"), MAX_LENGTH(50))
        email: str = F(DESC("User's email address"), MAX_LENGTH(100))
        is_active: bool = F(DESC("Account status"), DEFAULT(True))
        created_at: datetime.datetime = F(DESC("Creation time"))
        profile_data: Optional[dict] = F(DESC("Additional profile information"))
    
    # Create instance
    user = User(
        id=1,
        username="testuser",
        email="test@example.com",
        is_active=True,
        created_at=datetime.datetime.now(),
        profile_data={"bio": "Test user"}
    )
    
    # Test serialization
    user_dict = user.to_dict()
    assert user_dict['username'] == "testuser", f"Expected 'testuser', got {user_dict['username']}"
    assert user_dict['email'] == "test@example.com", f"Expected 'test@example.com', got {user_dict['email']}"
    assert user_dict['is_active'] is True, f"Expected True, got {user_dict['is_active']}"
    assert user_dict['profile_data'] == {"bio": "Test user"}, f"Expected profile data, got {user_dict['profile_data']}"
    
    # Test JSON serialization
    user_json = user.to_json()
    assert isinstance(user_json, str), "JSON serialization should return string"
    
    # Test deserialization
    user_from_dict = User.from_dict(user_dict)
    assert user_from_dict.username == "testuser", "Deserialized username should match"
    assert user_from_dict.email == "test@example.com", "Deserialized email should match"
    assert user_from_dict.is_active is True, "Deserialized is_active should match"
    
    # Test JSON deserialization
    user_from_json = User.from_json(user_json)
    assert user_from_json.username == "testuser", "JSON deserialized username should match"
    
    print("✓ Serialization test passed")


def test_error_handling():
    """Test error handling for various scenarios"""
    print("Testing error handling...")
    
    # Test unsupported type
    try:
        class BadWrapper(DjangoTypeWrapper, table='testapp.BadWrapper'):
            bad_field: complex = F(DESC("This should fail"))  # complex is not supported
        assert False, "Should have raised UnsupportedTypeError"
    except Exception as e:
        assert "UnsupportedTypeError" in str(type(e)), f"Expected UnsupportedTypeError, got {type(e)}"
    
    # Test invalid table name
    try:
        class BadTable(DjangoTypeWrapper, table='invalid_table_name'):
            name: str = F(MAX_LENGTH(50))
        assert False, "Should have raised ModelGenerationError"
    except Exception as e:
        assert "ModelGenerationError" in str(type(e)), f"Expected ModelGenerationError, got {type(e)}"
    
    # Test conflicting field attributes
    try:
        class ConflictingFields(DjangoTypeWrapper, table='testapp.ConflictingFields'):
            name: str = F(PK, PK)  # Multiple PK attributes
        assert False, "Should have raised InvalidFieldAttributeError"
    except Exception as e:
        assert "InvalidFieldAttributeError" in str(type(e)), f"Expected InvalidFieldAttributeError, got {type(e)}"
    
    print("✓ Error handling test passed")


def run_all_tests():
    """Run all integration tests"""
    print("Running Django Type Wrapper Integration Tests")
    print("=" * 50)
    
    try:
        test_basic_wrapper_class()
        test_inheritance()
        test_relationships()
        test_serialization()
        test_error_handling()
        
        print("=" * 50)
        print("✅ All integration tests passed!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


if __name__ == "__main__":
    # Set up minimal Django settings for testing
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
    
    run_all_tests()