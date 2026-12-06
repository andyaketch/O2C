from decimal import Decimal
from django.conf import settings
from django.db import models


class Product(models.Model):
    sku = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=120)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    stock = models.IntegerField(default=0)

    class Meta:
        # The database itself refuses negative stock, even if our code has a bug.
        constraints = [models.CheckConstraint(condition=models.Q(stock__gte=0), name="stock_non_negative")]

    def __str__(self):
        return self.sku


class State(models.TextChoices):
    QUOTE = "quote"
    ORDER = "order"
    RESERVED = "reserved"
    PAID = "paid"
    RELEASED = "released"
    DISPATCHED = "dispatched"
    INVOICED = "invoiced"
    CANCELLED = "cancelled"   # not reachable yet: this is your Task 1


class Order(models.Model):
    customer = models.CharField(max_length=120)
    state = models.CharField(max_length=20, choices=State.choices, default=State.QUOTE)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def total(self):
        return sum((l.quantity * l.unit_price for l in self.lines.all()), Decimal("0"))


class OrderLine(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(quantity__gt=0), name="line_qty_positive")]


class OrderEvent(models.Model):
    """Append-only history of every state change."""
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="events")
    from_state = models.CharField(max_length=20)
    to_state = models.CharField(max_length=20)
    by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+")
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]


class Payment(models.Model):
    receipt = models.CharField(max_length=40, unique=True)   # the duplicate guard
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    received_at = models.DateTimeField(auto_now_add=True)
