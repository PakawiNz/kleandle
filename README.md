# Django Type Wrapper

A powerful Django extension that allows you to define Django models using Python type hints and a concise field attribute syntax. The wrapper class serves dual purposes: it acts as both a model definition template and a serializer for data conversion.

## Features

- **Type Hint Driven**: Automatically infer Django field types from Python type hints
- **Concise Field Attributes**: Use F() syntax for field configuration with attributes like PK, INDEX, DESC(), UNIQUE(), etc.
- **Dual Purpose**: Combines model definition and serialization in one class
- **Inheritance Support**: Full support for field inheritance with proper ordering
- **Relationship Handling**: Foreign keys, many-to-many relationships, and forward references
- **Comprehensive Validation**: Field attribute validation and type checking
- **Error Handling**: Detailed error messages with context for debugging
- **Serialization**: Built-in to_dict(), to_json(), from_dict(), and from_json() methods

## Quick Start

### Installation

```bash
pip install django-type-wrapper
```

### Basic Usage

```python
import datetime
from typing import Optional, List
from django.db import models
from django_type_wrapper import DjangoTypeWrapper, F, DESC, PK, INDEX, MAX_LENGTH, DEFAULT, UNIQUE, ON_DELETE, RELATED_NAME

# Define a base model with common fields
class BaseModel(DjangoTypeWrapper):
    id: int = F(PK)
    created_at: datetime.datetime = F(DESC("Creation time"), DEFAULT(datetime.datetime.now))
    updated_at: datetime.datetime = F(DESC("Last update time"), DEFAULT(datetime.datetime.now))

# Define your models using type hints and F() attributes
class User(BaseModel, table='myapp.User'):
    username: str = F(DESC("User's login name"), INDEX, MAX_LENGTH(50), UNIQUE())
    email: str = F(DESC("User's email address"), MAX_LENGTH(100), UNIQUE())
    first_name: str = F(DESC("First name"), MAX_LENGTH(50))
    last_name: str = F(DESC("Last name"), MAX_LENGTH(50))
    is_active: bool = F(DESC("Account status"), DEFAULT(True))
    profile_data: Optional[dict] = F(DESC("Additional profile information"))

class Post(BaseModel, table='myapp.Post'):
    title: str = F(DESC("Post title"), MAX_LENGTH(200), INDEX)
    content: str = F(DESC("Post content"))
    author: User = F(DESC("Post author"), ON_DELETE(models.CASCADE), RELATED_NAME("posts"))
    tags: List['Tag'] = F(DESC("Post tags"), RELATED_NAME("posts"))

class Tag(BaseModel, table='myapp.Tag'):
    name: str = F(DESC("Tag name"), INDEX, MAX_LENGTH(50), UNIQUE())
```

### Using as Serializer

```python
# Create instances
user = User(
    username="johndoe",
    email="john@example.com",
    first_name="John",
    last_name="Doe",
    profile_data={"bio": "Software developer"}
)

# Serialize to dictionary
user_dict = user.to_dict()
print(user_dict)
# Output: {'id': None, 'username': 'johndoe', 'email': 'john@example.com', ...}

# Serialize to JSON
user_json = user.to_json()
print(user_json)
# Output: '{"id": null, "username": "johndoe", "email": "john@example.com", ...}'

# Deserialize from dictionary
user_data = {
    "username": "janedoe",
    "email": "jane@example.com",
    "first_name": "Jane",
    "last_name": "Doe"
}
user_from_dict = User.from_dict(user_data)

# Deserialize from JSON
user_from_json = User.from_json(user_json)
```

### Django Integration

```python
# Access the generated Django model
UserModel = User.get_django_model()

# Use with Django ORM
django_user = UserModel.objects.create(
    username="django_user",
    email="django@example.com",
    first_name="Django",
    last_name="User"
)

# Check if model exists
if User.has_django_model():
    print(f"Table name: {User.get_table_name()}")
    print(f"Field names: {User.get_field_names()}")
```

## Type Mapping

Django Type Wrapper automatically maps Python types to Django field types:

| Python Type | Django Field |
|-------------|--------------|
| `str` | `CharField` |
| `int` | `IntegerField` |
| `float` | `FloatField` |
| `bool` | `BooleanField` |
| `datetime.datetime` | `DateTimeField` |
| `datetime.date` | `DateField` |
| `datetime.time` | `TimeField` |
| `uuid.UUID` | `UUIDField` |
| `decimal.Decimal` | `DecimalField` |
| `dict` | `JSONField` |
| `bytes` | `BinaryField` |
| `Optional[Type]` | Same as Type with `null=True, blank=True` |
| `ModelClass` | `ForeignKey` |
| `List[ModelClass]` | `ManyToManyField` |

## Field Attributes

Use the `F()` function to specify field attributes:

### Core Attributes

- `PK` - Primary key field
- `INDEX` - Database index
- `DESC("description")` - Field description (help_text)
- `MAX_LENGTH(n)` - Maximum length for text fields
- `DEFAULT(value)` - Default value

- `UNIQUE()` - Unique constraint
- `UNIQUE("group_name")` - Unique together constraint

### Relationship Attributes

- `ON_DELETE(action)` - Foreign key deletion behavior
- `RELATED_NAME("name")` - Reverse relationship name

### Validation Attributes

- `VALIDATOR(func)` - Custom validator function

### Examples

```python
class Product(DjangoTypeWrapper, table='shop.Product'):
    # Primary key
    id: int = F(PK)
    
    # Text fields with constraints
    name: str = F(DESC("Product name"), MAX_LENGTH(100), INDEX)
    sku: str = F(DESC("Stock keeping unit"), MAX_LENGTH(50), UNIQUE())
    
    # Numeric fields with defaults
    price: decimal.Decimal = F(DESC("Product price"), DEFAULT(0))
    stock: int = F(DESC("Stock quantity"), DEFAULT(0))
    
    # Optional fields
    description: Optional[str] = F(DESC("Product description"), MAX_LENGTH(1000))
    
    # Relationships
    category: 'Category' = F(DESC("Product category"), ON_DELETE(models.CASCADE))
    tags: List['Tag'] = F(DESC("Product tags"), RELATED_NAME("products"))
    
    # Custom validation
    def validate_price(value):
        if value < 0:
            raise ValueError("Price cannot be negative")
    
    validated_price: decimal.Decimal = F(VALIDATOR(validate_price))
```

## Unique Constraints

Django Type Wrapper supports both individual and grouped unique constraints:

### Individual Unique

```python
class User(DjangoTypeWrapper, table='myapp.User'):
    username: str = F(MAX_LENGTH(50), UNIQUE())  # Individual unique constraint
    email: str = F(MAX_LENGTH(100), UNIQUE())    # Individual unique constraint
```

### Unique Together (Groups)

```python
class Order(DjangoTypeWrapper, table='myapp.Order'):
    customer_id: int = F(UNIQUE("customer_order"))
    order_number: str = F(MAX_LENGTH(20), UNIQUE("customer_order"))
    product_id: int = F(UNIQUE("product_location"))
    warehouse: str = F(MAX_LENGTH(10), UNIQUE("product_location"))
```

This creates two `unique_together` constraints:
- `(customer_id, order_number)` - Same customer can't have duplicate order numbers
- `(product_id, warehouse)` - Same product can't be in same location twice

## Inheritance

Django Type Wrapper supports field inheritance with proper ordering:

```python
class TimestampMixin(DjangoTypeWrapper):
    created_at: datetime.datetime = F(DESC("Creation time"))
    updated_at: datetime.datetime = F(DESC("Update time"))

class BaseModel(TimestampMixin):
    id: int = F(PK)

class User(BaseModel, table='myapp.User'):
    username: str = F(MAX_LENGTH(50))
    email: str = F(MAX_LENGTH(100))

# Field order: id, created_at, updated_at, username, email
# Parent fields always come before child fields
```

### Field Overriding

Child classes can override parent field definitions:

```python
class Parent(DjangoTypeWrapper):
    name: str = F(MAX_LENGTH(50))
    status: str = F(MAX_LENGTH(20), DEFAULT("active"))

class Child(Parent):
    name: str = F(MAX_LENGTH(100), INDEX)  # Override with different attributes
    description: str = F(MAX_LENGTH(200))  # New field
```

## Relationships

### Foreign Keys

```python
class User(DjangoTypeWrapper, table='myapp.User'):
    id: int = F(PK)
    username: str = F(MAX_LENGTH(50))

class Profile(DjangoTypeWrapper, table='myapp.Profile'):
    id: int = F(PK)
    user: User = F(ON_DELETE(models.CASCADE), RELATED_NAME("profile"))
    bio: Optional[str] = F(MAX_LENGTH(500))
```

### Many-to-Many

```python
class Tag(DjangoTypeWrapper, table='myapp.Tag'):
    id: int = F(PK)
    name: str = F(MAX_LENGTH(50))

class Post(DjangoTypeWrapper, table='myapp.Post'):
    id: int = F(PK)
    title: str = F(MAX_LENGTH(200))
    tags: List[Tag] = F(RELATED_NAME("posts"))
```

### Forward References

For circular relationships, use string type hints:

```python
class Category(DjangoTypeWrapper, table='myapp.Category'):
    id: int = F(PK)
    name: str = F(MAX_LENGTH(100))
    parent: Optional['Category'] = F(ON_DELETE(models.CASCADE), RELATED_NAME("children"))
```

## Serialization

### Nested Relationships

Django Type Wrapper automatically handles nested serialization:

```python
user = User(username="john", email="john@example.com")
post = Post(title="My Post", content="Content", author=user)

post_dict = post.to_dict()
# Output: {
#     'title': 'My Post',
#     'content': 'Content',
#     'author': {
#         'username': 'john',
#         'email': 'john@example.com'
#     }
# }
```

### Type-Aware Serialization

Different Python types are serialized appropriately:

```python
class Event(DjangoTypeWrapper):
    id: int = F(PK)
    name: str = F(MAX_LENGTH(100))
    start_time: datetime.datetime
    event_id: uuid.UUID
    metadata: dict

event = Event(
    name="Conference",
    start_time=datetime.datetime(2023, 6, 15, 14, 30),
    event_id=uuid.uuid4(),
    metadata={"location": "San Francisco"}
)

event_dict = event.to_dict()
# Output: {
#     'name': 'Conference',
#     'start_time': '2023-06-15T14:30:00',  # ISO format
#     'event_id': 'f47ac10b-58cc-4372-a567-0e02b2c3d479',  # String
#     'metadata': {'location': 'San Francisco'}  # Dict preserved
# }
```

## Validation

### Field Validation

```python
def validate_username(value):
    if len(value) < 3:
        raise ValueError("Username must be at least 3 characters")
    if not value.isalnum():
        raise ValueError("Username must be alphanumeric")

class User(DjangoTypeWrapper, table='myapp.User'):
    username: str = F(MAX_LENGTH(50), VALIDATOR(validate_username))
    email: str = F(MAX_LENGTH(100))

# Validation occurs during deserialization
try:
    user = User.from_dict({"username": "ab", "email": "test@example.com"})
except ValueError as e:
    print(e)  # "Validation failed for field 'username': Username must be at least 3 characters"
```

### Required Field Validation

```python
class User(DjangoTypeWrapper):
    id: int = F(PK)
    username: str = F(MAX_LENGTH(50))  # Required
    email: str = F(MAX_LENGTH(100))    # Required
    bio: Optional[str] = F(MAX_LENGTH(500))  # Optional

# Missing required fields raise validation errors
try:
    user = User.from_dict({"username": "john"})  # Missing email
except ValueError as e:
    print(e)  # "Required field 'email' cannot be None"
```

## Error Handling

Django Type Wrapper provides detailed error messages with context:

### Unsupported Types

```python
try:
    class BadWrapper(DjangoTypeWrapper):
        bad_field: complex  # Unsupported type
except UnsupportedTypeError as e:
    print(e)
    # "Unsupported type hint: <class 'complex'>. Supported types: str, int, float, bool, ..."
```

### Invalid Field Attributes

```python
try:
    class BadWrapper(DjangoTypeWrapper):
        id: int = F(PK, PK)  # Multiple PK attributes
except InvalidFieldAttributeError as e:
    print(e)
    # "Multiple __PK attributes specified | Conflicting attributes: PK, PK"
```

### Model Generation Errors

```python
try:
    class BadWrapper(DjangoTypeWrapper, table='InvalidFormat'):  # Invalid table format
        id: int = F(PK)
except ModelGenerationError as e:
    print(e)
    # "Invalid table format: InvalidFormat. Expected 'app.ModelName'"
```

## Migration from Django Models

### Before (Django Models)

```python
from django.db import models

class User(models.Model):
    username = models.CharField(max_length=50, unique=True, db_index=True, help_text="User's login name")
    email = models.CharField(max_length=100, unique=True, help_text="User's email address")
    first_name = models.CharField(max_length=50, help_text="First name")
    last_name = models.CharField(max_length=50, help_text="Last name")
    is_active = models.BooleanField(default=True, help_text="Account status")
    profile_data = models.JSONField(null=True, blank=True, help_text="Additional profile information")
    created_at = models.DateTimeField(auto_now_add=True, help_text="Creation time")
    updated_at = models.DateTimeField(auto_now=True, help_text="Last update time")
    
    class Meta:
        app_label = 'myapp'
        db_table = 'myapp_user'
```

### After (Django Type Wrapper)

```python
from django_type_wrapper import DjangoTypeWrapper, F, DESC, PK, INDEX, MAX_LENGTH, DEFAULT, UNIQUE
import datetime
from typing import Optional

class User(DjangoTypeWrapper, table='myapp.User'):
    id: int = F(PK)
    username: str = F(DESC("User's login name"), INDEX, MAX_LENGTH(50), UNIQUE())
    email: str = F(DESC("User's email address"), MAX_LENGTH(100), UNIQUE())
    first_name: str = F(DESC("First name"), MAX_LENGTH(50))
    last_name: str = F(DESC("Last name"), MAX_LENGTH(50))
    is_active: bool = F(DESC("Account status"), DEFAULT(True))
    profile_data: Optional[dict] = F(DESC("Additional profile information"))
    created_at: datetime.datetime = F(DESC("Creation time"), DEFAULT(datetime.datetime.now))
    updated_at: datetime.datetime = F(DESC("Last update time"), DEFAULT(datetime.datetime.now))
```

### Benefits of Migration

1. **Type Safety**: Python type hints provide IDE support and type checking
2. **Concise Syntax**: Less verbose than Django model definitions
3. **Built-in Serialization**: No need for separate serializers
4. **Better Inheritance**: Cleaner field inheritance patterns
5. **Validation**: Built-in field validation during serialization/deserialization

## Advanced Usage

### Custom Type Serializers

Register custom serializers for your own types:

```python
from django_type_wrapper.serializers import TypeSerializerRegistry, TypeSerializer

class CustomType:
    def __init__(self, value):
        self.value = value

class CustomTypeSerializer(TypeSerializer):
    def serialize(self, value: CustomType) -> str:
        return f"custom:{value.value}"
    
    def deserialize(self, value: str, target_type) -> CustomType:
        if isinstance(value, str) and value.startswith("custom:"):
            return CustomType(value[7:])
        return value

# Register the custom serializer
TypeSerializerRegistry.register_serializer(CustomType, CustomTypeSerializer())
```

### Dynamic Model Generation

```python
def create_user_model(app_name: str):
    class User(DjangoTypeWrapper, table=f'{app_name}.User'):
        id: int = F(PK)
        username: str = F(MAX_LENGTH(50), UNIQUE())
        email: str = F(MAX_LENGTH(100))
    
    return User

# Create models for different apps
AdminUser = create_user_model('admin')
CustomerUser = create_user_model('customer')
```

### Conditional Field Attributes

```python
class User(DjangoTypeWrapper, table='myapp.User'):
    id: int = F(PK)
    username: str = F(MAX_LENGTH(50), UNIQUE())
    
    # Conditional attributes based on environment
    email: str = F(
        MAX_LENGTH(100),
        UNIQUE() if settings.UNIQUE_EMAILS else None
    ).filter(None)  # Remove None attributes
```

## Testing

Django Type Wrapper includes comprehensive test utilities:

```python
import unittest
from django_type_wrapper.test_utils import WrapperTestCase

class TestUserModel(WrapperTestCase):
    def test_user_creation(self):
        user = User(username="test", email="test@example.com")
        self.assertEqual(user.username, "test")
    
    def test_user_serialization(self):
        user = User(username="test", email="test@example.com")
        user_dict = user.to_dict()
        restored_user = User.from_dict(user_dict)
        self.assertEqual(restored_user.username, user.username)
```

## Performance Considerations

### Model Caching

Django Type Wrapper caches generated Django models to avoid regeneration:

```python
# First access generates the model
UserModel1 = User.get_django_model()

# Subsequent accesses use cached model
UserModel2 = User.get_django_model()

assert UserModel1 is UserModel2  # Same object
```

### Lazy Field Definition

Field definitions are created lazily during class creation, not during field access.

### Memory Usage

- Field definitions are shared across instances
- Django models are cached per wrapper class
- Serialization uses type-specific serializers for efficiency

## Troubleshooting

### Common Issues

1. **UnsupportedTypeError**: Check that your type hints use supported Python types
2. **InvalidFieldAttributeError**: Verify field attribute combinations are valid
3. **ModelGenerationError**: Ensure table names follow 'app.ModelName' format
4. **Import Errors**: Make sure Django is properly configured before importing

### Debug Mode

Enable debug logging to see detailed information:

```python
import logging
logging.getLogger('django_type_wrapper').setLevel(logging.DEBUG)
```

### Field Inspection

Inspect field definitions for debugging:

```python
# Get all field names
field_names = User.get_field_names()

# Get specific field definition
username_field = User.get_field_definition('username')
print(f"Type: {username_field.python_type}")
print(f"Django field: {username_field.django_field_class}")
print(f"Optional: {username_field.is_optional}")
print(f"Relationship: {username_field.is_relationship}")
```

## API Reference

### DjangoTypeWrapper

Base class for all wrapper classes.

#### Class Methods

- `get_django_model()` - Returns the generated Django model
- `has_django_model()` - Checks if Django model exists
- `get_table_name()` - Returns the table name
- `get_field_names()` - Returns list of field names
- `get_field_definition(name)` - Returns field definition
- `from_dict(data)` - Creates instance from dictionary
- `from_json(json_str)` - Creates instance from JSON string

#### Instance Methods

- `to_dict()` - Serializes instance to dictionary
- `to_json()` - Serializes instance to JSON string

### Field Attributes

#### Core Attributes

- `PK` - Primary key
- `INDEX` - Database index
- `DESC(text)` - Description/help text
- `MAX_LENGTH(n)` - Maximum length
- `DEFAULT(value)` - Default value

- `UNIQUE(group_name=None)` - Unique constraint

#### Relationship Attributes

- `ON_DELETE(action)` - Foreign key deletion behavior
- `RELATED_NAME(name)` - Reverse relationship name

#### Validation Attributes

- `VALIDATOR(func)` - Custom validator function

### Exceptions

- `UnsupportedTypeError` - Unsupported type hint
- `InvalidFieldAttributeError` - Invalid field attribute combination
- `ModelGenerationError` - Django model generation failure
- `ModelReferenceError` - Model reference resolution failure

## Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for version history and changes.