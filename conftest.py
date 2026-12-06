from decimal import Decimal
import pytest
from django.contrib.auth.models import User
from shop.models import Order, OrderLine, Product


@pytest.fixture
def clerk(db):
    return User.objects.create_user("clerk", password="x")

@pytest.fixture
def approver(db):
    return User.objects.create_user("approver", password="x")

@pytest.fixture
def product(db):
    return Product.objects.create(sku="A1", name="Widget", price=Decimal("100.00"), stock=10)

@pytest.fixture
def make_order(clerk, product):
    def _make(qty=3, state="quote"):
        o = Order.objects.create(customer="Acme", created_by=clerk, state=state)
        OrderLine.objects.create(order=o, product=product, quantity=qty, unit_price=product.price)
        return o
    return _make
