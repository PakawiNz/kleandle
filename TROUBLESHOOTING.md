# Troubleshooting Guide

This guide helps you resolve common issues when using Django Type Wrapper.

## Table of Contents

- [Common Errors](#common-errors)
- [Type Hint Issues](#type-hint-issues)
- [Field Attribute Problems](#field-attribute-problems)
- [Model Generation Issues](#model-generation-issues)
- [Serialization Problems](#serialization-problems)
- [Relationship Issues](#relationship-issues)
- [Performance Issues](#performance-issues)
- [Debugging Tips](#debugging-tips)

## Common Errors

### UnsupportedTypeError

**Error Message**: `UnsupportedTypeError: Unsupported type hint: <class 'complex'>`

**Cause**: You're using a Python type that Django Type Wrapper doesn't support.

**Solution**:
```python
# ❌ Unsupported type
class BadWrapper(DjangoTypeWrapper):
    complex_field: complex  # Not supported

# ✅ Use supported types
class GoodWrapper(DjangoTypeWrapper):
    text_field: str
    number_field: int
    json_field: dict  # For complex data
```

**Supported Types**:
- `str`, `int`, `float`, `bool`
- `datetime.datetime`, `datetime.date`, `datetime.time`
- `uuid.UUID`, `decimal.Decimal`
- `dict`, `bytes`
- `Optional[Type]`, `List[ModelClass]`

### InvalidFieldAttributeError

**Error Message**: `InvalidFieldAttributeError: Multiple __PK attributes specified`

**Cause**: You have conflicting or duplicate field attributes.

**Common Issues**:

1. **Multiple Primary Keys**
```python
# ❌ Multiple PK attributes
class BadWrapper(DjangoTypeWrapper):
    id: int = F(PK, PK)  # Error!

# ✅ Single PK attribute
class GoodWrapper(DjangoTypeWrapper):
    id: int = F(PK)
```

2. **Multiple Descriptions**
```python
# ❌ Multiple descriptions
class BadWrapper(DjangoTypeWrapper):
    name: str = F(DESC("First"), DESC("Second"))  # Error!

# ✅ Single description
class GoodWrapper(DjangoTypeWrapper):
    name: str = F(DESC("User name"))
```

3. **Multiple Descriptions**
```python
# ❌ Multiple descriptions
class BadWrapper(DjangoTypeWrapper):
    name: str = F(DESC("First"), DESC("Second"))  # Error!

# ✅ Single description
class GoodWrapper(DjangoTypeWrapper):
    name: str = F(DESC("User name"))
```

### ModelGenerationError

**Error Message**: `ModelGenerationError: Invalid table format: InvalidFormat. Expected 'app.ModelName'`

**Cause**: Table name doesn't follow the required format.

**Solution**:
```python
# ❌ Invalid table formats
class BadWrapper1(DjangoTypeWrapper, table='InvalidFormat'):  # No dot
    pass

class BadWrapper2(DjangoTypeWrapper, table='.ModelName'):  # No app
    pass

class BadWrapper3(DjangoTypeWrapper, table='app.'):  # No model
    pass

# ✅ Correct table format
class GoodWrapper(DjangoTypeWrapper, table='myapp.MyModel'):
    id: int = F(PK)
```

## Type Hint Issues

### Optional Types Not Working

**Problem**: Optional fields are not being treated as optional.

**Solution**:
```python
from typing import Optional

# ❌ Wrong way
class BadWrapper(DjangoTypeWrapper):
    name: str = None  # Not optional in Django Type Wrapper

# ✅ Correct way
class GoodWrapper(DjangoTypeWrapper):
    name: Optional[str] = F(MAX_LENGTH(50))
```

### List Types for Relationships

**Problem**: Using List for non-relationship fields.

**Solution**:
```python
# ❌ List with basic types
class BadWrapper(DjangoTypeWrapper):
    tags: List[str]  # Error! List must contain model classes

# ✅ List with model classes
class Tag(DjangoTypeWrapper, table='myapp.Tag'):
    name: str = F(MAX_LENGTH(50))

class GoodWrapper(DjangoTypeWrapper, table='myapp.Post'):
    tags: List[Tag] = F(RELATED_NAME("posts"))
```

### Forward References

**Problem**: Circular relationship references causing errors.

**Solution**:
```python
# ✅ Use string type hints for forward references
class Category(DjangoTypeWrapper, table='myapp.Category'):
    id: int = F(PK)
    name: str = F(MAX_LENGTH(100))
    parent: Optional['Category'] = F(ON_DELETE(models.CASCADE))
    children: List['Category'] = F(RELATED_NAME("parent"))
```

## Field Attribute Problems

### MAX_LENGTH with Wrong Field Types

**Problem**: Using MAX_LENGTH with non-text fields.

**Solution**:
```python
# ❌ MAX_LENGTH with integer field
class BadWrapper(DjangoTypeWrapper):
    age: int = F(MAX_LENGTH(3))  # Error!

# ✅ MAX_LENGTH with text fields only
class GoodWrapper(DjangoTypeWrapper):
    name: str = F(MAX_LENGTH(50))
    age: int = F(DEFAULT(0))
```

### Relationship Attributes on Wrong Fields

**Problem**: Using relationship attributes on non-relationship fields.

**Solution**:
```python
# ❌ ON_DELETE on non-relationship field
class BadWrapper(DjangoTypeWrapper):
    name: str = F(ON_DELETE(models.CASCADE))  # Error!

# ✅ ON_DELETE on relationship fields
class User(DjangoTypeWrapper, table='myapp.User'):
    id: int = F(PK)

class GoodWrapper(DjangoTypeWrapper, table='myapp.Profile'):
    user: User = F(ON_DELETE(models.CASCADE))
```

### UNIQUE Constraint Conflicts

**Problem**: Mixing individual and group UNIQUE constraints.

**Solution**:
```python
# ❌ Mixing individual and group unique
class BadWrapper(DjangoTypeWrapper):
    name: str = F(UNIQUE(), UNIQUE("group1"))  # Error!

# ✅ Use either individual or group unique
class GoodWrapper1(DjangoTypeWrapper):
    name: str = F(UNIQUE())  # Individual unique

class GoodWrapper2(DjangoTypeWrapper):
    field1: str = F(UNIQUE("group1"))  # Group unique
    field2: str = F(UNIQUE("group1"))  # Same group
```

## Model Generation Issues

### Django Not Configured

**Problem**: Django settings not configured before importing.

**Solution**:
```python
# ✅ Configure Django before importing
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
        SECRET_KEY='your-secret-key',
    )
    django.setup()

# Now import Django Type Wrapper
from django_type_wrapper import DjangoTypeWrapper
```

### Model Cache Issues

**Problem**: Changes to wrapper class not reflected in Django model.

**Solution**:
```python
# Clear model cache if needed
from django_type_wrapper.model_cache import ModelCache
ModelCache._cache.clear()

# Or restart Python interpreter for development
```

### App Label Issues

**Problem**: Django model has wrong app label.

**Solution**:
```python
# ✅ Ensure table name has correct app
class MyModel(DjangoTypeWrapper, table='correct_app.MyModel'):
    id: int = F(PK)

# Check generated model
model = MyModel.get_django_model()
print(model._meta.app_label)  # Should be 'correct_app'
```

## Serialization Problems

### Datetime Serialization Issues

**Problem**: Datetime fields not serializing correctly.

**Solution**:
```python
import datetime

class Event(DjangoTypeWrapper):
    start_time: datetime.datetime
    end_date: datetime.date

event = Event(
    start_time=datetime.datetime(2023, 6, 15, 14, 30, 0),
    end_date=datetime.date(2023, 6, 15)
)

# Serializes to ISO format strings
event_dict = event.to_dict()
print(event_dict['start_time'])  # "2023-06-15T14:30:00"
print(event_dict['end_date'])    # "2023-06-15"

# Deserializes back to datetime objects
restored_event = Event.from_dict(event_dict)
print(type(restored_event.start_time))  # <class 'datetime.datetime'>
```

### Nested Relationship Serialization

**Problem**: Nested relationships not serializing properly.

**Solution**:
```python
# ✅ Ensure related objects have to_dict method
class User(DjangoTypeWrapper, table='myapp.User'):
    id: int = F(PK)
    username: str = F(MAX_LENGTH(50))

class Post(DjangoTypeWrapper, table='myapp.Post'):
    id: int = F(PK)
    title: str = F(MAX_LENGTH(200))
    author: User = F(ON_DELETE(models.CASCADE))

user = User(id=1, username="john")
post = Post(id=1, title="My Post", author=user)

# This works because User has to_dict method
post_dict = post.to_dict()
print(post_dict['author'])  # {'id': 1, 'username': 'john'}
```

### JSON Serialization Errors

**Problem**: JSON serialization fails with certain data types.

**Solution**:
```python
import uuid
import decimal

class Product(DjangoTypeWrapper):
    id: uuid.UUID
    price: decimal.Decimal

product = Product(
    id=uuid.uuid4(),
    price=decimal.Decimal('19.99')
)

# ✅ Use to_json() method which handles type conversion
json_str = product.to_json()

# ❌ Don't use json.dumps directly
import json
# json.dumps(product.to_dict())  # May fail with UUID/Decimal
```

## Relationship Issues

### Foreign Key Default on_delete

**Problem**: Foreign key fields need on_delete behavior.

**Solution**:
```python
# ✅ Django Type Wrapper sets sensible defaults
class Profile(DjangoTypeWrapper, table='myapp.Profile'):
    user: User  # Required FK gets on_delete=CASCADE by default
    optional_user: Optional[User]  # Optional FK gets on_delete=SET_NULL

# ✅ Or specify explicitly
class Profile(DjangoTypeWrapper, table='myapp.Profile'):
    user: User = F(ON_DELETE(models.PROTECT))
```

### Many-to-Many Field Issues

**Problem**: Many-to-many relationships not working correctly.

**Solution**:
```python
# ✅ Use List[ModelClass] for many-to-many
class Tag(DjangoTypeWrapper, table='myapp.Tag'):
    name: str = F(MAX_LENGTH(50))

class Post(DjangoTypeWrapper, table='myapp.Post'):
    title: str = F(MAX_LENGTH(200))
    tags: List[Tag] = F(RELATED_NAME("posts"))

# ✅ Serialization handles lists correctly
tag1 = Tag(name="python")
tag2 = Tag(name="django")
post = Post(title="My Post", tags=[tag1, tag2])

post_dict = post.to_dict()
print(post_dict['tags'])  # [{'name': 'python'}, {'name': 'django'}]
```

### Circular Relationship Issues

**Problem**: Circular relationships causing import or definition errors.

**Solution**:
```python
# ✅ Use string type hints
class User(DjangoTypeWrapper, table='myapp.User'):
    id: int = F(PK)
    username: str = F(MAX_LENGTH(50))
    friends: List['User'] = F(RELATED_NAME("friend_of"))
    mentor: Optional['User'] = F(ON_DELETE(models.SET_NULL), RELATED_NAME("mentees"))
```

## Performance Issues

### Model Cache Growing Too Large

**Problem**: Model cache consuming too much memory.

**Solution**:
```python
# Clear cache periodically in long-running processes
from django_type_wrapper.model_cache import ModelCache

def clear_model_cache():
    ModelCache._cache.clear()

# Or implement cache size limits
class LimitedModelCache(ModelCache):
    MAX_CACHE_SIZE = 100
    
    @classmethod
    def get_or_create_model(cls, wrapper_class, table):
        if len(cls._cache) > cls.MAX_CACHE_SIZE:
            cls._cache.clear()
        return super().get_or_create_model(wrapper_class, table)
```

### Slow Serialization

**Problem**: Serialization is slow for large objects.

**Solution**:
```python
# ✅ Avoid deep nesting in serialization
class User(DjangoTypeWrapper):
    # Only serialize essential fields
    def to_dict_minimal(self):
        return {
            'id': self.id,
            'username': self.username
        }

# ✅ Use pagination for large lists
def serialize_users_paginated(users, page_size=100):
    for i in range(0, len(users), page_size):
        batch = users[i:i + page_size]
        yield [user.to_dict() for user in batch]
```

## Debugging Tips

### Enable Debug Logging

```python
import logging

# Enable debug logging for Django Type Wrapper
logging.getLogger('django_type_wrapper').setLevel(logging.DEBUG)

# Create console handler
handler = logging.StreamHandler()
handler.setLevel(logging.DEBUG)

# Add handler to logger
logger = logging.getLogger('django_type_wrapper')
logger.addHandler(handler)
```

### Inspect Field Definitions

```python
# Check field definitions
class MyWrapper(DjangoTypeWrapper):
    name: str = F(MAX_LENGTH(50))
    age: int

# Inspect fields
for field_name, field_def in MyWrapper._field_definitions.items():
    print(f"Field: {field_name}")
    print(f"  Type: {field_def.python_type}")
    print(f"  Django Field: {field_def.django_field_class}")
    print(f"  Optional: {field_def.is_optional}")
    print(f"  Relationship: {field_def.is_relationship}")
    if field_def.field_descriptor:
        print(f"  Attributes: {field_def.field_descriptor.attributes}")
```

### Check Generated Django Model

```python
# Inspect generated Django model
if MyWrapper.has_django_model():
    model = MyWrapper.get_django_model()
    print(f"Model: {model}")
    print(f"App Label: {model._meta.app_label}")
    print(f"DB Table: {model._meta.db_table}")
    
    # Check fields
    for field in model._meta.fields:
        print(f"  {field.name}: {type(field).__name__}")
        if hasattr(field, 'max_length'):
            print(f"    max_length: {field.max_length}")
        if hasattr(field, 'null'):
            print(f"    null: {field.null}")
```

### Test Serialization Step by Step

```python
# Test serialization components
wrapper = MyWrapper(name="test", age=25)

# Check individual field serialization
for field_name, field_def in MyWrapper._field_definitions.items():
    value = getattr(wrapper, field_name, None)
    if value is not None:
        serialized = wrapper._serialize_field_value(value, field_def)
        print(f"{field_name}: {value} -> {serialized}")
```

### Validate Field Attributes

```python
# Test field attribute validation
from django_type_wrapper.fields import F, PK, DESC, MAX_LENGTH

try:
    # This should work
    descriptor = F(DESC("Test"), MAX_LENGTH(50))
    print("Valid descriptor created")
except Exception as e:
    print(f"Error: {e}")

try:
    # This should fail
    descriptor = F(PK, PK)
except Exception as e:
    print(f"Expected error: {e}")
```

## Getting Help

If you're still having issues:

1. **Check the Examples**: Look at `examples.py` for working code
2. **Run Tests**: Run the test suite to see if your environment is set up correctly
3. **Create Minimal Example**: Create a minimal example that reproduces your issue
4. **Check GitHub Issues**: Search for similar issues
5. **Ask for Help**: Create a new issue with your minimal example

### Minimal Example Template

```python
import os
import django
from django.conf import settings

# Configure Django
if not settings.configured:
    settings.configure(
        DEBUG=True,
        DATABASES={'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}},
        INSTALLED_APPS=['django.contrib.contenttypes', 'django.contrib.auth'],
        SECRET_KEY='test-key',
    )
    django.setup()

from django_type_wrapper import DjangoTypeWrapper, F, PK, MAX_LENGTH

# Your minimal example here
class TestWrapper(DjangoTypeWrapper, table='test.TestModel'):
    id: int = F(PK)
    name: str = F(MAX_LENGTH(50))

# Test the issue
try:
    instance = TestWrapper(name="test")
    result = instance.to_dict()
    print("Success:", result)
except Exception as e:
    print("Error:", e)
```

This template helps isolate the issue and makes it easier for others to help you.