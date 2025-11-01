#!/usr/bin/env python3
"""
Example usage of Django Type Wrapper system.

Demonstrates all features including inheritance, relationships, serialization,
and Django ORM integration.
"""

# Set up Django settings first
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
        SECRET_KEY='example-secret-key',
    )
    django.setup()

import datetime
import uuid
from typing import Optional, List
from django.db import models

from django_type_wrapper import (
    DjangoTypeWrapper, F, DESC, ON_DELETE, RELATED_NAME, 
    PK, INDEX, MAX_LENGTH, DEFAULT, UNIQUE
)


# Base wrapper class with common fields (Requirement 5.1, 5.2)
class BaseModel(DjangoTypeWrapper):
    """Base model with common timestamp fields"""
    id: int = F(PK)
    created_at: datetime.datetime = F(DESC("Creation time"), DEFAULT(datetime.datetime.now))
    updated_at: datetime.datetime = F(DESC("Last update time"), DEFAULT(datetime.datetime.now))


# User model with various field types (Requirement 1.1, 1.2, 1.3, 1.4)
class User(BaseModel, table='myapp.User'):
    """User model demonstrating basic field types and attributes"""
    username: str = F(DESC("User's login name"), INDEX, MAX_LENGTH(50), UNIQUE())
    email: str = F(DESC("User's email address"), MAX_LENGTH(100), UNIQUE())
    first_name: str = F(DESC("First name"), MAX_LENGTH(50))
    last_name: str = F(DESC("Last name"), MAX_LENGTH(50))
    is_active: bool = F(DESC("Account status"), DEFAULT(True))
    is_staff: bool = F(DESC("Staff status"), DEFAULT(False))
    date_joined: datetime.date = F(DESC("Date joined"), DEFAULT(datetime.date.today))
    profile_data: Optional[dict] = F(DESC("Additional profile information"))
    avatar_uuid: Optional[uuid.UUID] = F(DESC("Avatar UUID"))


# Profile model with foreign key relationship (Requirement 4.2, 4.4)
class Profile(BaseModel, table='myapp.Profile'):
    """User profile with foreign key relationship"""
    user: User = F(DESC("Associated user"), ON_DELETE(models.CASCADE), RELATED_NAME("profile"))
    bio: Optional[str] = F(DESC("User biography"), MAX_LENGTH(500))
    website: Optional[str] = F(DESC("Personal website"), MAX_LENGTH(200))
    location: Optional[str] = F(DESC("Location"), MAX_LENGTH(100))
    birth_date: Optional[datetime.date] = F(DESC("Birth date"))


# Tag model for many-to-many relationships
class Tag(BaseModel, table='myapp.Tag'):
    """Tag model for categorization"""
    name: str = F(DESC("Tag name"), INDEX, MAX_LENGTH(50), UNIQUE())
    description: Optional[str] = F(DESC("Tag description"), MAX_LENGTH(200))
    color: str = F(DESC("Tag color"), MAX_LENGTH(7), DEFAULT("#000000"))  # Hex color


# Category model with self-referential relationship
class Category(BaseModel, table='myapp.Category'):
    """Category with hierarchical structure"""
    name: str = F(DESC("Category name"), MAX_LENGTH(100), UNIQUE())
    slug: str = F(DESC("URL slug"), MAX_LENGTH(100), UNIQUE(), INDEX)
    description: Optional[str] = F(DESC("Category description"), MAX_LENGTH(500))
    parent: Optional['Category'] = F(
        DESC("Parent category"), 
        ON_DELETE(models.CASCADE), 
        RELATED_NAME("children")
    )


# Post model with multiple relationships (Requirement 4.3, 4.5)
class Post(BaseModel, table='myapp.Post'):
    """Blog post with multiple relationships"""
    title: str = F(DESC("Post title"), MAX_LENGTH(200), INDEX)
    slug: str = F(DESC("URL slug"), MAX_LENGTH(200), UNIQUE(), INDEX)
    content: str = F(DESC("Post content"))
    excerpt: Optional[str] = F(DESC("Post excerpt"), MAX_LENGTH(500))
    status: str = F(DESC("Post status"), MAX_LENGTH(20), DEFAULT("draft"))
    
    # Relationships
    author: User = F(DESC("Post author"), ON_DELETE(models.CASCADE), RELATED_NAME("posts"))
    category: Category = F(DESC("Post category"), ON_DELETE(models.CASCADE), RELATED_NAME("posts"))
    tags: List[Tag] = F(DESC("Post tags"), RELATED_NAME("posts"))
    
    # Metadata
    view_count: int = F(DESC("View count"), DEFAULT(0))
    published_at: Optional[datetime.datetime] = F(DESC("Publication date"))


# Comment model with nested relationships
class Comment(BaseModel, table='myapp.Comment'):
    """Comment model with nested structure"""
    post: Post = F(DESC("Related post"), ON_DELETE(models.CASCADE), RELATED_NAME("comments"))
    author: User = F(DESC("Comment author"), ON_DELETE(models.CASCADE), RELATED_NAME("comments"))
    parent: Optional['Comment'] = F(
        DESC("Parent comment"), 
        ON_DELETE(models.CASCADE), 
        RELATED_NAME("replies")
    )
    content: str = F(DESC("Comment content"))
    is_approved: bool = F(DESC("Approval status"), DEFAULT(False))


# Order model demonstrating UNIQUE group constraints
class Order(BaseModel, table='myapp.Order'):
    """Order model demonstrating unique_together constraints"""
    customer_id: int = F(DESC("Customer ID"), UNIQUE("customer_order"))
    order_number: str = F(DESC("Order number within customer"), MAX_LENGTH(20), UNIQUE("customer_order"))
    product_id: int = F(DESC("Product ID"), UNIQUE("product_location"))
    warehouse_location: str = F(DESC("Warehouse location"), MAX_LENGTH(10), UNIQUE("product_location"))
    quantity: int = F(DESC("Order quantity"), DEFAULT(1))
    status: str = F(DESC("Order status"), MAX_LENGTH(20), DEFAULT("pending"))
    
    # This creates two unique_together constraints:
    # - (customer_id, order_number) - same customer can't have duplicate order numbers
    # - (product_id, warehouse_location) - same product can't be in same location twice


def demonstrate_basic_usage():
    """Demonstrate basic wrapper class usage"""
    print("=== Basic Usage Demo ===")
    
    # Create user instance
    user = User(
        username="johndoe",
        email="john@example.com",
        first_name="John",
        last_name="Doe",
        profile_data={"bio": "Software developer", "interests": ["Python", "Django"]}
    )
    
    print(f"Created user: {user}")
    print(f"User dict: {user.to_dict()}")
    print(f"User JSON: {user.to_json()}")
    
    # Test deserialization
    user_data = {
        "username": "janedoe",
        "email": "jane@example.com",
        "first_name": "Jane",
        "last_name": "Doe",
        "is_active": True
    }
    
    user_from_dict = User.from_dict(user_data)
    print(f"User from dict: {user_from_dict}")
    
    # Access Django model
    UserModel = User.get_django_model()
    print(f"Django model: {UserModel}")
    print(f"Model fields: {[f.name for f in UserModel._meta.fields]}")


def demonstrate_relationships():
    """Demonstrate relationship handling"""
    print("\n=== Relationships Demo ===")
    
    # Create related instances
    user = User(username="author", email="author@example.com", first_name="Author")
    
    category = Category(name="Technology", slug="technology")
    
    tag1 = Tag(name="Python", color="#3776ab")
    tag2 = Tag(name="Django", color="#092e20")
    
    # Create post with relationships
    post = Post(
        title="Getting Started with Django Type Wrapper",
        slug="django-type-wrapper-intro",
        content="This is a comprehensive guide...",
        author=user,
        category=category,
        tags=[tag1, tag2],
        status="published"
    )
    
    print(f"Created post: {post}")
    
    # Test nested serialization (Requirement 4.5)
    post_dict = post.to_dict()
    print(f"Post with relationships: {post_dict}")
    
    # Test relationship field detection
    author_field = Post.get_field_definition('author')
    print(f"Author field is relationship: {author_field.is_relationship}")
    print(f"Author field related model: {author_field.related_model}")


def demonstrate_inheritance():
    """Demonstrate inheritance patterns"""
    print("\n=== Inheritance Demo ===")
    
    # Show field inheritance
    print(f"User fields: {User.get_field_names()}")
    print(f"Post fields: {Post.get_field_names()}")
    
    # Verify parent fields come first
    user_fields = list(User._field_definitions.keys())
    base_fields = ['id', 'created_at', 'updated_at']
    user_specific_fields = ['username', 'email', 'first_name', 'last_name', 'is_active', 'is_staff', 'date_joined', 'profile_data', 'avatar_uuid']
    
    print(f"Field order: {user_fields}")
    
    # Check that base fields come first
    base_positions = [user_fields.index(f) for f in base_fields if f in user_fields]
    user_positions = [user_fields.index(f) for f in user_specific_fields if f in user_fields]
    
    print(f"Base field positions: {base_positions}")
    print(f"User field positions: {user_positions}")
    print(f"Inheritance order correct: {max(base_positions) < min(user_positions)}")


def demonstrate_unique_constraints():
    """Demonstrate UNIQUE constraint functionality"""
    print("\n=== UNIQUE Constraints Demo ===")
    
    # Get Django models
    UserModel = User.get_django_model()
    OrderModel = Order.get_django_model()
    
    # Show individual unique constraints
    print("Individual unique constraints:")
    username_field = UserModel._meta.get_field('username')
    email_field = UserModel._meta.get_field('email')
    print(f"  username.unique: {username_field.unique}")
    print(f"  email.unique: {email_field.unique}")
    
    # Show unique_together constraints
    print(f"\nOrder model unique_together: {OrderModel._meta.unique_together}")
    
    # Show that grouped fields don't have individual unique=True
    customer_field = OrderModel._meta.get_field('customer_id')
    order_number_field = OrderModel._meta.get_field('order_number')
    print(f"  customer_id.unique: {customer_field.unique} (part of group)")
    print(f"  order_number.unique: {order_number_field.unique} (part of group)")


def demonstrate_django_integration():
    """Demonstrate Django ORM integration"""
    print("\n=== Django Integration Demo ===")
    
    # Get Django models
    UserModel = User.get_django_model()
    PostModel = Post.get_django_model()
    
    print(f"User Django model: {UserModel}")
    print(f"Post Django model: {PostModel}")
    
    # Show model metadata
    print(f"User table name: {UserModel._meta.db_table}")
    print(f"Post table name: {PostModel._meta.db_table}")
    
    # Show field types
    for field in UserModel._meta.fields:
        print(f"  {field.name}: {type(field).__name__}")
    
    print("\nPost model relationships:")
    for field in PostModel._meta.fields:
        if hasattr(field, 'related_model'):
            print(f"  {field.name}: {field.related_model}")


def demonstrate_error_handling():
    """Demonstrate error handling"""
    print("\n=== Error Handling Demo ===")
    
    # Test validation during deserialization
    try:
        invalid_data = {"username": "test"}  # Missing required email
        User.from_dict(invalid_data)
    except ValueError as e:
        print(f"Validation error caught: {e}")
    
    # Test field attribute conflicts
    try:
        class BadModel(DjangoTypeWrapper, table='test.BadModel'):
            name: str = F(PK, PK)  # Multiple PK attributes
    except Exception as e:
        print(f"Field attribute error caught: {type(e).__name__}: {e}")
    
    # Test unsupported type
    try:
        class UnsupportedModel(DjangoTypeWrapper, table='test.UnsupportedModel'):
            bad_field: complex = F(DESC("This will fail"))
    except Exception as e:
        print(f"Unsupported type error caught: {type(e).__name__}: {e}")


def run_examples():
    """Run all example demonstrations"""
    print("Django Type Wrapper - Example Usage")
    print("=" * 50)
    
    demonstrate_basic_usage()
    demonstrate_relationships()
    demonstrate_inheritance()
    demonstrate_unique_constraints()
    demonstrate_django_integration()
    demonstrate_error_handling()
    
    print("\n" + "=" * 50)
    print("✅ All examples completed successfully!")


if __name__ == "__main__":
    run_examples()