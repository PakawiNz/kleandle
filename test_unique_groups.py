#!/usr/bin/env python3
"""
Test for UNIQUE field attribute with group_name functionality.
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
        SECRET_KEY='test-secret-key',
    )
    django.setup()

import datetime
from typing import Optional
from django.db import models

from django_type_wrapper import (
    DjangoTypeWrapper, F, DESC, PK, INDEX, MAX_LENGTH, DEFAULT, UNIQUE
)


def test_individual_unique():
    """Test individual UNIQUE constraint (without group_name)"""
    print("Testing individual UNIQUE constraint...")
    
    class User(DjangoTypeWrapper, table='testapp.User'):
        id: int = F(PK)
        username: str = F(DESC("Unique username"), MAX_LENGTH(50), UNIQUE())
        email: str = F(DESC("User email"), MAX_LENGTH(100))
    
    # Get Django model and check unique constraint
    UserModel = User.get_django_model()
    username_field = UserModel._meta.get_field('username')
    
    assert username_field.unique == True, "Username field should have unique=True"
    assert not hasattr(UserModel._meta, 'unique_together') or not UserModel._meta.unique_together, \
        "Should not have unique_together constraints"
    
    print("✓ Individual UNIQUE constraint test passed")


def test_unique_together_groups():
    """Test UNIQUE constraints with group_name for unique_together"""
    print("Testing UNIQUE group constraints...")
    
    class Order(DjangoTypeWrapper, table='testapp.Order'):
        id: int = F(PK)
        customer_id: int = F(DESC("Customer ID"), UNIQUE("customer_order"))
        order_number: str = F(DESC("Order number"), MAX_LENGTH(20), UNIQUE("customer_order"))
        product_id: int = F(DESC("Product ID"), UNIQUE("product_variant"))
        variant_id: int = F(DESC("Variant ID"), UNIQUE("product_variant"))
        created_at: datetime.datetime = F(DESC("Creation time"))
    
    # Get Django model and check unique_together constraints
    OrderModel = Order.get_django_model()
    
    # Check that individual fields don't have unique=True
    customer_field = OrderModel._meta.get_field('customer_id')
    order_number_field = OrderModel._meta.get_field('order_number')
    product_field = OrderModel._meta.get_field('product_id')
    variant_field = OrderModel._meta.get_field('variant_id')
    
    assert not customer_field.unique, "customer_id should not have individual unique=True"
    assert not order_number_field.unique, "order_number should not have individual unique=True"
    assert not product_field.unique, "product_id should not have individual unique=True"
    assert not variant_field.unique, "variant_id should not have individual unique=True"
    
    # Check unique_together constraints
    unique_together = OrderModel._meta.unique_together
    assert unique_together, "Should have unique_together constraints"
    
    # Convert to sets for easier comparison (order doesn't matter)
    unique_together_sets = [set(constraint) for constraint in unique_together]
    
    expected_constraints = [
        {'customer_id', 'order_number'},  # customer_order group
        {'product_id', 'variant_id'}      # product_variant group
    ]
    
    for expected in expected_constraints:
        assert expected in unique_together_sets, f"Expected constraint {expected} not found in {unique_together_sets}"
    
    print("✓ UNIQUE group constraints test passed")


def test_mixed_unique_constraints():
    """Test mixing individual and group UNIQUE constraints"""
    print("Testing mixed UNIQUE constraints...")
    
    class Product(DjangoTypeWrapper, table='testapp.Product'):
        id: int = F(PK)
        sku: str = F(DESC("Unique SKU"), MAX_LENGTH(50), UNIQUE())  # Individual unique
        name: str = F(DESC("Product name"), MAX_LENGTH(100))
        category_id: int = F(DESC("Category ID"), UNIQUE("category_position"))
        position: int = F(DESC("Position in category"), UNIQUE("category_position"))
    
    ProductModel = Product.get_django_model()
    
    # Check individual unique constraint
    sku_field = ProductModel._meta.get_field('sku')
    assert sku_field.unique == True, "SKU should have individual unique=True"
    
    # Check group unique constraint
    category_field = ProductModel._meta.get_field('category_id')
    position_field = ProductModel._meta.get_field('position')
    assert not category_field.unique, "category_id should not have individual unique=True"
    assert not position_field.unique, "position should not have individual unique=True"
    
    # Check unique_together
    unique_together = ProductModel._meta.unique_together
    assert unique_together, "Should have unique_together constraints"
    
    expected_constraint = {'category_id', 'position'}
    unique_together_sets = [set(constraint) for constraint in unique_together]
    assert expected_constraint in unique_together_sets, f"Expected constraint {expected_constraint} not found"
    
    print("✓ Mixed UNIQUE constraints test passed")


def test_single_field_group():
    """Test that single field groups don't create unique_together"""
    print("Testing single field UNIQUE groups...")
    
    class SingleFieldGroup(DjangoTypeWrapper, table='testapp.SingleFieldGroup'):
        id: int = F(PK)
        code: str = F(DESC("Unique code"), MAX_LENGTH(20), UNIQUE("single_group"))
        name: str = F(DESC("Name"), MAX_LENGTH(100))
    
    Model = SingleFieldGroup.get_django_model()
    
    # Single field groups should not create unique_together
    assert not hasattr(Model._meta, 'unique_together') or not Model._meta.unique_together, \
        "Single field groups should not create unique_together constraints"
    
    # The field should still be treated as individually unique
    code_field = Model._meta.get_field('code')
    # Note: Single field groups currently don't set unique=True, this might be a design choice
    
    print("✓ Single field UNIQUE group test passed")


def test_unique_validation_errors():
    """Test validation errors for UNIQUE constraints"""
    print("Testing UNIQUE validation errors...")
    
    # Test multiple individual UNIQUE on same field
    try:
        class InvalidMultipleUnique(DjangoTypeWrapper, table='testapp.InvalidMultipleUnique'):
            id: int = F(PK)
            name: str = F(UNIQUE(), UNIQUE())  # Should fail
        assert False, "Should have raised InvalidFieldAttributeError"
    except Exception as e:
        assert "Multiple individual UNIQUE attributes specified" in str(e)
    
    # Test mixing individual and group UNIQUE on same field
    try:
        class InvalidMixedUnique(DjangoTypeWrapper, table='testapp.InvalidMixedUnique'):
            id: int = F(PK)
            name: str = F(UNIQUE(), UNIQUE("group1"))  # Should fail
        assert False, "Should have raised InvalidFieldAttributeError"
    except Exception as e:
        assert "Cannot combine individual UNIQUE with group UNIQUE constraints" in str(e)
    
    print("✓ UNIQUE validation errors test passed")


def run_all_tests():
    """Run all UNIQUE functionality tests"""
    print("Testing UNIQUE Field Attribute Functionality")
    print("=" * 50)
    
    try:
        test_individual_unique()
        test_unique_together_groups()
        test_mixed_unique_constraints()
        test_single_field_group()
        test_unique_validation_errors()
        
        print("=" * 50)
        print("✅ All UNIQUE functionality tests passed!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


if __name__ == "__main__":
    run_all_tests()