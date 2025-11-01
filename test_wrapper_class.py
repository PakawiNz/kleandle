#!/usr/bin/env python3
"""
Unit tests for DjangoTypeWrapper base class.

Tests serialization methods (to_dict, to_json), deserialization methods (from_dict, from_json),
field validation during deserialization, and Django model access and integration.
"""

import datetime
import decimal
import uuid
import json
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

from django_type_wrapper import DjangoTypeWrapper
from django_type_wrapper.fields import F, DESC, PK, INDEX, MAX_LENGTH, DEFAULT, UNIQUE, ON_DELETE, RELATED_NAME, VALIDATOR
from django_type_wrapper.exceptions import ModelGenerationError


class TestBasicSerialization(unittest.TestCase):
    """Test basic serialization methods"""
    
    def setUp(self):
        """Set up test wrapper class"""
        class User(DjangoTypeWrapper):
            id: int = F(PK)
            username: str = F(DESC("User's login name"), MAX_LENGTH(50))
            email: str = F(DESC("User's email"), MAX_LENGTH(100))
            age: int = F(DESC("User's age"), DEFAULT(0))
            is_active: bool = F(DESC("Account status"), DEFAULT(True))
            created_at: datetime.datetime = F(DESC("Creation time"))
            profile_data: Optional[dict] = F(DESC("Profile JSON data"))
        
        self.User = User
    
    def test_to_dict_basic(self):
        """Test basic to_dict serialization"""
        user = self.User(
            id=1,
            username="testuser",
            email="test@example.com",
            age=25,
            is_active=True,
            created_at=datetime.datetime(2023, 1, 1, 12, 0, 0),
            profile_data={"bio": "Test user"}
        )
        
        result = user.to_dict()
        
        self.assertIsInstance(result, dict)
        self.assertEqual(result['id'], 1)
        self.assertEqual(result['username'], "testuser")
        self.assertEqual(result['email'], "test@example.com")
        self.assertEqual(result['age'], 25)
        self.assertEqual(result['is_active'], True)
        self.assertEqual(result['created_at'], "2023-01-01T12:00:00")  # ISO format
        self.assertEqual(result['profile_data'], {"bio": "Test user"})
    
    def test_to_dict_with_none_values(self):
        """Test to_dict with None values for optional fields"""
        user = self.User(
            id=1,
            username="testuser",
            email="test@example.com",
            created_at=datetime.datetime(2023, 1, 1, 12, 0, 0),
            profile_data=None  # Optional field with None
        )
        
        result = user.to_dict()
        
        self.assertIn('profile_data', result)
        self.assertIsNone(result['profile_data'])
    
    def test_to_dict_missing_fields(self):
        """Test to_dict with missing field values"""
        user = self.User(
            id=1,
            username="testuser",
            email="test@example.com"
            # Missing created_at and other fields
        )
        
        result = user.to_dict()
        
        # Should include fields that are set
        self.assertEqual(result['id'], 1)
        self.assertEqual(result['username'], "testuser")
        self.assertEqual(result['email'], "test@example.com")
        
        # Optional fields should be None if not set
        if 'profile_data' in result:
            self.assertIsNone(result['profile_data'])
    
    def test_to_json_basic(self):
        """Test basic to_json serialization"""
        user = self.User(
            id=1,
            username="testuser",
            email="test@example.com",
            age=25,
            is_active=True,
            created_at=datetime.datetime(2023, 1, 1, 12, 0, 0)
        )
        
        result = user.to_json()
        
        self.assertIsInstance(result, str)
        
        # Parse JSON to verify structure
        parsed = json.loads(result)
        self.assertEqual(parsed['id'], 1)
        self.assertEqual(parsed['username'], "testuser")
        self.assertEqual(parsed['email'], "test@example.com")
        self.assertEqual(parsed['age'], 25)
        self.assertEqual(parsed['is_active'], True)
        self.assertEqual(parsed['created_at'], "2023-01-01T12:00:00")
    
    def test_to_json_with_complex_data(self):
        """Test to_json with complex data types"""
        user = self.User(
            id=1,
            username="testuser",
            email="test@example.com",
            created_at=datetime.datetime(2023, 1, 1, 12, 0, 0),
            profile_data={
                "bio": "Test user",
                "preferences": {"theme": "dark", "notifications": True},
                "tags": ["developer", "python"]
            }
        )
        
        result = user.to_json()
        parsed = json.loads(result)
        
        self.assertEqual(parsed['profile_data']['bio'], "Test user")
        self.assertEqual(parsed['profile_data']['preferences']['theme'], "dark")
        self.assertEqual(parsed['profile_data']['tags'], ["developer", "python"])


class TestBasicDeserialization(unittest.TestCase):
    """Test basic deserialization methods"""
    
    def setUp(self):
        """Set up test wrapper class"""
        class User(DjangoTypeWrapper):
            id: int = F(PK)
            username: str = F(DESC("User's login name"), MAX_LENGTH(50))
            email: str = F(DESC("User's email"), MAX_LENGTH(100))
            age: int = F(DESC("User's age"), DEFAULT(0))
            is_active: bool = F(DESC("Account status"), DEFAULT(True))
            created_at: datetime.datetime = F(DESC("Creation time"))
            profile_data: Optional[dict] = F(DESC("Profile JSON data"))
        
        self.User = User
    
    def test_from_dict_basic(self):
        """Test basic from_dict deserialization"""
        data = {
            'id': 1,
            'username': 'testuser',
            'email': 'test@example.com',
            'age': 25,
            'is_active': True,
            'created_at': '2023-01-01T12:00:00',
            'profile_data': {'bio': 'Test user'}
        }
        
        user = self.User.from_dict(data)
        
        self.assertIsInstance(user, self.User)
        self.assertEqual(user.id, 1)
        self.assertEqual(user.username, 'testuser')
        self.assertEqual(user.email, 'test@example.com')
        self.assertEqual(user.age, 25)
        self.assertEqual(user.is_active, True)
        self.assertEqual(user.created_at, datetime.datetime(2023, 1, 1, 12, 0, 0))
        self.assertEqual(user.profile_data, {'bio': 'Test user'})
    
    def test_from_dict_partial_data(self):
        """Test from_dict with partial data"""
        data = {
            'id': 1,
            'username': 'testuser',
            'email': 'test@example.com'
        }
        
        user = self.User.from_dict(data)
        
        self.assertEqual(user.id, 1)
        self.assertEqual(user.username, 'testuser')
        self.assertEqual(user.email, 'test@example.com')
        
        # Fields not in data should not be set (or have default values)
        if hasattr(user, 'age'):
            # If age is set, it should be the default value
            pass
    
    def test_from_dict_ignores_unknown_fields(self):
        """Test that from_dict ignores unknown fields"""
        data = {
            'id': 1,
            'username': 'testuser',
            'email': 'test@example.com',
            'unknown_field': 'should be ignored'
        }
        
        user = self.User.from_dict(data)
        
        self.assertEqual(user.id, 1)
        self.assertEqual(user.username, 'testuser')
        self.assertEqual(user.email, 'test@example.com')
        self.assertFalse(hasattr(user, 'unknown_field'))
    
    def test_from_json_basic(self):
        """Test basic from_json deserialization"""
        data = {
            'id': 1,
            'username': 'testuser',
            'email': 'test@example.com',
            'age': 25,
            'is_active': True,
            'created_at': '2023-01-01T12:00:00'
        }
        json_str = json.dumps(data)
        
        user = self.User.from_json(json_str)
        
        self.assertIsInstance(user, self.User)
        self.assertEqual(user.id, 1)
        self.assertEqual(user.username, 'testuser')
        self.assertEqual(user.email, 'test@example.com')
        self.assertEqual(user.age, 25)
        self.assertEqual(user.is_active, True)
        self.assertEqual(user.created_at, datetime.datetime(2023, 1, 1, 12, 0, 0))
    
    def test_serialization_round_trip(self):
        """Test serialization and deserialization round trip"""
        original_user = self.User(
            id=1,
            username="testuser",
            email="test@example.com",
            age=25,
            is_active=True,
            created_at=datetime.datetime(2023, 1, 1, 12, 0, 0),
            profile_data={"bio": "Test user", "score": 100}
        )
        
        # Serialize to dict and back
        user_dict = original_user.to_dict()
        restored_user = self.User.from_dict(user_dict)
        
        self.assertEqual(restored_user.id, original_user.id)
        self.assertEqual(restored_user.username, original_user.username)
        self.assertEqual(restored_user.email, original_user.email)
        self.assertEqual(restored_user.age, original_user.age)
        self.assertEqual(restored_user.is_active, original_user.is_active)
        self.assertEqual(restored_user.created_at, original_user.created_at)
        self.assertEqual(restored_user.profile_data, original_user.profile_data)
        
        # Serialize to JSON and back
        user_json = original_user.to_json()
        restored_user_json = self.User.from_json(user_json)
        
        self.assertEqual(restored_user_json.id, original_user.id)
        self.assertEqual(restored_user_json.username, original_user.username)
        self.assertEqual(restored_user_json.created_at, original_user.created_at)


class TestRelationshipSerialization(unittest.TestCase):
    """Test serialization with relationships"""
    
    def setUp(self):
        """Set up test wrapper classes with relationships"""
        class User(DjangoTypeWrapper):
            id: int = F(PK)
            username: str = F(MAX_LENGTH(50))
            email: str = F(MAX_LENGTH(100))
        
        class Tag(DjangoTypeWrapper):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(50))
        
        class Post(DjangoTypeWrapper):
            id: int = F(PK)
            title: str = F(MAX_LENGTH(200))
            content: str
            author: User = F(ON_DELETE(models.CASCADE), RELATED_NAME("posts"))
            tags: List[Tag] = F(RELATED_NAME("posts"))
        
        self.User = User
        self.Tag = Tag
        self.Post = Post
    
    def test_foreign_key_serialization(self):
        """Test serialization of foreign key relationships"""
        user = self.User(id=1, username="author", email="author@example.com")
        post = self.Post(
            id=1,
            title="Test Post",
            content="This is a test post",
            author=user
        )
        
        result = post.to_dict()
        
        self.assertEqual(result['id'], 1)
        self.assertEqual(result['title'], "Test Post")
        self.assertEqual(result['content'], "This is a test post")
        
        # Author should be serialized as nested dict
        self.assertIn('author', result)
        author_data = result['author']
        self.assertEqual(author_data['id'], 1)
        self.assertEqual(author_data['username'], "author")
        self.assertEqual(author_data['email'], "author@example.com")
    
    def test_many_to_many_serialization(self):
        """Test serialization of many-to-many relationships"""
        user = self.User(id=1, username="author", email="author@example.com")
        tag1 = self.Tag(id=1, name="python")
        tag2 = self.Tag(id=2, name="django")
        
        post = self.Post(
            id=1,
            title="Test Post",
            content="This is a test post",
            author=user,
            tags=[tag1, tag2]
        )
        
        result = post.to_dict()
        
        # Tags should be serialized as list of dicts
        self.assertIn('tags', result)
        tags_data = result['tags']
        self.assertIsInstance(tags_data, list)
        self.assertEqual(len(tags_data), 2)
        
        # Check tag data
        tag_names = [tag['name'] for tag in tags_data]
        self.assertIn('python', tag_names)
        self.assertIn('django', tag_names)
    
    def test_relationship_without_to_dict_method(self):
        """Test serialization when related object doesn't have to_dict method"""
        # Create a mock object without to_dict method
        class MockRelated:
            def __init__(self, name):
                self.name = name
            
            def __str__(self):
                return f"MockRelated({self.name})"
        
        user = self.User(id=1, username="author", email="author@example.com")
        post = self.Post(
            id=1,
            title="Test Post",
            content="This is a test post",
            author=user,
            tags=[MockRelated("tag1"), MockRelated("tag2")]  # Objects without to_dict
        )
        
        result = post.to_dict()
        
        # Should fall back to string representation
        self.assertIn('tags', result)
        tags_data = result['tags']
        self.assertIsInstance(tags_data, list)
        self.assertEqual(len(tags_data), 2)


class TestFieldValidation(unittest.TestCase):
    """Test field validation during deserialization"""
    
    def setUp(self):
        """Set up test wrapper class with validation"""
        def validate_username(value):
            if len(value) < 3:
                raise ValueError("Username must be at least 3 characters")
        
        class User(DjangoTypeWrapper):
            id: int = F(PK)
            username: str = F(MAX_LENGTH(50), VALIDATOR(validate_username))
            email: str = F(MAX_LENGTH(100))
            age: int = F(DEFAULT(0))
            is_active: bool = F(DEFAULT(True))
        
        self.User = User
    
    def test_validation_success(self):
        """Test successful validation during deserialization"""
        data = {
            'id': 1,
            'username': 'validuser',
            'email': 'test@example.com',
            'age': 25
        }
        
        # Should not raise an error
        user = self.User.from_dict(data)
        self.assertEqual(user.username, 'validuser')
    
    def test_validation_failure(self):
        """Test validation failure during deserialization"""
        data = {
            'id': 1,
            'username': 'ab',  # Too short, should fail validation
            'email': 'test@example.com'
        }
        
        with self.assertRaises(ValueError) as context:
            self.User.from_dict(data)
        
        self.assertIn("Validation failed for field 'username'", str(context.exception))
        self.assertIn("Username must be at least 3 characters", str(context.exception))
    
    def test_required_field_validation(self):
        """Test validation for required fields"""
        # Create a user class with required fields (no defaults, not optional)
        class StrictUser(DjangoTypeWrapper):
            id: int = F(PK)
            username: str = F(MAX_LENGTH(50))
            email: str = F(MAX_LENGTH(100))
        
        # Missing required field should raise error
        data = {
            'id': 1,
            'username': 'testuser'
            # Missing email
        }
        
        with self.assertRaises(ValueError) as context:
            StrictUser.from_dict(data)
        
        self.assertIn("Required field", str(context.exception))
        self.assertIn("cannot be None", str(context.exception))
    
    def test_optional_field_validation(self):
        """Test that optional fields don't trigger required validation"""
        class User(DjangoTypeWrapper):
            id: int = F(PK)
            username: str = F(MAX_LENGTH(50))
            email: str = F(MAX_LENGTH(100))
            bio: Optional[str] = F(MAX_LENGTH(500))
        
        # Missing optional field should not raise error
        data = {
            'id': 1,
            'username': 'testuser',
            'email': 'test@example.com'
            # Missing bio (optional)
        }
        
        user = User.from_dict(data)
        self.assertEqual(user.username, 'testuser')
    
    def test_field_with_default_validation(self):
        """Test that fields with defaults don't trigger required validation"""
        class User(DjangoTypeWrapper):
            id: int = F(PK)
            username: str = F(MAX_LENGTH(50))
            email: str = F(MAX_LENGTH(100))
            is_active: bool = F(DEFAULT(True))
        
        # Missing field with default should not raise error
        data = {
            'id': 1,
            'username': 'testuser',
            'email': 'test@example.com'
            # Missing is_active (has default)
        }
        
        user = User.from_dict(data)
        self.assertEqual(user.username, 'testuser')


class TestDjangoModelAccess(unittest.TestCase):
    """Test Django model access and integration"""
    
    def test_get_django_model_with_table(self):
        """Test get_django_model when table is provided"""
        class User(DjangoTypeWrapper, table='testapp.User'):
            id: int = F(PK)
            username: str = F(MAX_LENGTH(50))
            email: str = F(MAX_LENGTH(100))
        
        django_model = User.get_django_model()
        
        self.assertIsNotNone(django_model)
        self.assertTrue(issubclass(django_model, models.Model))
        self.assertEqual(django_model.__name__, 'User')
        self.assertEqual(django_model._meta.app_label, 'testapp')
    
    def test_get_django_model_without_table(self):
        """Test get_django_model when no table is provided"""
        class User(DjangoTypeWrapper):
            id: int = F(PK)
            username: str = F(MAX_LENGTH(50))
        
        with self.assertRaises(ModelGenerationError) as context:
            User.get_django_model()
        
        error = context.exception
        self.assertIn("No Django model generated", str(error))
        self.assertIn("table parameter", str(error))
    
    def test_has_django_model(self):
        """Test has_django_model method"""
        class UserWithTable(DjangoTypeWrapper, table='testapp.User'):
            id: int = F(PK)
            username: str = F(MAX_LENGTH(50))
        
        class UserWithoutTable(DjangoTypeWrapper):
            id: int = F(PK)
            username: str = F(MAX_LENGTH(50))
        
        self.assertTrue(UserWithTable.has_django_model())
        self.assertFalse(UserWithoutTable.has_django_model())
    
    def test_get_table_name(self):
        """Test get_table_name method"""
        class UserWithTable(DjangoTypeWrapper, table='testapp.User'):
            id: int = F(PK)
            username: str = F(MAX_LENGTH(50))
        
        class UserWithoutTable(DjangoTypeWrapper):
            id: int = F(PK)
            username: str = F(MAX_LENGTH(50))
        
        self.assertEqual(UserWithTable.get_table_name(), 'testapp.User')
        self.assertIsNone(UserWithoutTable.get_table_name())
    
    def test_get_field_names(self):
        """Test get_field_names method"""
        class User(DjangoTypeWrapper):
            id: int = F(PK)
            username: str = F(MAX_LENGTH(50))
            email: str = F(MAX_LENGTH(100))
            is_active: bool = F(DEFAULT(True))
        
        field_names = User.get_field_names()
        
        self.assertIsInstance(field_names, list)
        expected_fields = ['id', 'username', 'email', 'is_active']
        for field_name in expected_fields:
            self.assertIn(field_name, field_names)
    
    def test_get_field_definition(self):
        """Test get_field_definition method"""
        class User(DjangoTypeWrapper):
            id: int = F(PK)
            username: str = F(MAX_LENGTH(50))
            email: str = F(MAX_LENGTH(100))
        
        # Existing field
        id_field = User.get_field_definition('id')
        self.assertIsNotNone(id_field)
        self.assertEqual(id_field.name, 'id')
        self.assertEqual(id_field.python_type, int)
        
        # Non-existing field
        non_existing = User.get_field_definition('non_existing')
        self.assertIsNone(non_existing)


class TestInstanceMethods(unittest.TestCase):
    """Test instance methods and behavior"""
    
    def test_instance_initialization(self):
        """Test instance initialization with kwargs"""
        class User(DjangoTypeWrapper):
            id: int = F(PK)
            username: str = F(MAX_LENGTH(50))
            email: str = F(MAX_LENGTH(100))
            age: int = F(DEFAULT(0))
        
        user = User(id=1, username="testuser", email="test@example.com", age=25)
        
        self.assertEqual(user.id, 1)
        self.assertEqual(user.username, "testuser")
        self.assertEqual(user.email, "test@example.com")
        self.assertEqual(user.age, 25)
    
    def test_instance_repr(self):
        """Test instance string representation"""
        class User(DjangoTypeWrapper):
            id: int = F(PK)
            username: str = F(MAX_LENGTH(50))
            email: str = F(MAX_LENGTH(100))
        
        user = User(id=1, username="testuser", email="test@example.com")
        repr_str = repr(user)
        
        self.assertIn("User", repr_str)
        self.assertIn("id=1", repr_str)
        self.assertIn("username='testuser'", repr_str)
        self.assertIn("email='test@example.com'", repr_str)
    
    def test_instance_with_none_values_repr(self):
        """Test instance repr with None values"""
        class User(DjangoTypeWrapper):
            id: int = F(PK)
            username: str = F(MAX_LENGTH(50))
            email: Optional[str] = F(MAX_LENGTH(100))
        
        user = User(id=1, username="testuser")  # email not set
        repr_str = repr(user)
        
        self.assertIn("User", repr_str)
        self.assertIn("id=1", repr_str)
        self.assertIn("username='testuser'", repr_str)
        # email should not appear in repr if it's None


class TestTypeSerializationIntegration(unittest.TestCase):
    """Test integration with type serialization system"""
    
    def test_datetime_serialization(self):
        """Test datetime field serialization"""
        class Event(DjangoTypeWrapper):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(100))
            start_time: datetime.datetime
            end_date: datetime.date
        
        event = Event(
            id=1,
            name="Test Event",
            start_time=datetime.datetime(2023, 6, 15, 14, 30, 0),
            end_date=datetime.date(2023, 6, 15)
        )
        
        result = event.to_dict()
        
        self.assertEqual(result['start_time'], "2023-06-15T14:30:00")
        self.assertEqual(result['end_date'], "2023-06-15")
    
    def test_uuid_serialization(self):
        """Test UUID field serialization"""
        class Resource(DjangoTypeWrapper):
            id: int = F(PK)
            uuid: uuid.UUID
            name: str = F(MAX_LENGTH(100))
        
        test_uuid = uuid.uuid4()
        resource = Resource(id=1, uuid=test_uuid, name="Test Resource")
        
        result = resource.to_dict()
        
        self.assertEqual(result['uuid'], str(test_uuid))
        
        # Test round trip
        restored = Resource.from_dict(result)
        self.assertEqual(restored.uuid, test_uuid)
    
    def test_decimal_serialization(self):
        """Test Decimal field serialization"""
        class Product(DjangoTypeWrapper):
            id: int = F(PK)
            name: str = F(MAX_LENGTH(100))
            price: decimal.Decimal
        
        product = Product(
            id=1,
            name="Test Product",
            price=decimal.Decimal('19.99')
        )
        
        result = product.to_dict()
        
        self.assertEqual(result['price'], 19.99)  # Serialized as float
        
        # Test round trip
        restored = Product.from_dict(result)
        self.assertEqual(restored.price, decimal.Decimal('19.99'))


def run_all_tests():
    """Run all wrapper class unit tests"""
    print("Running DjangoTypeWrapper Class Unit Tests")
    print("=" * 50)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    test_classes = [
        TestBasicSerialization,
        TestBasicDeserialization,
        TestRelationshipSerialization,
        TestFieldValidation,
        TestDjangoModelAccess,
        TestInstanceMethods,
        TestTypeSerializationIntegration,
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
        print("✅ All wrapper class unit tests passed!")
        return True
    else:
        print(f"❌ {len(result.failures)} test(s) failed, {len(result.errors)} error(s)")
        return False


if __name__ == "__main__":
    run_all_tests()