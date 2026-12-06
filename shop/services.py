"""All business rules live here, not in views. Read this file first."""
from django.db import IntegrityError, transaction

from .models import Order, OrderEvent, Payment, Product

# Allowed moves. Anything not listed is rejected.
TRANSITIONS = {
    "quote": ["order"],
    "order": ["reserved"],
    "reserved": ["paid"],
    "paid": ["released"],
    "released": ["dispatched"],
    "dispatched": ["invoiced"],
    "invoiced": [],
    "cancelled": [],
}


class InvalidTransition(Exception): pass
class InsufficientStock(Exception): pass
class SegregationError(Exception): pass
class AmountMismatch(Exception): pass


def _move(order, new_state, user):
    """Change state and log it. Caller must hold the row lock."""
    if new_state not in TRANSITIONS[order.state]:
        raise InvalidTransition(f"{order.state} -> {new_state} is not allowed")
    OrderEvent.objects.create(order=order, from_state=order.state, to_state=new_state, by=user)
    order.state = new_state
    order.save(update_fields=["state", "updated_at"])


def check_segregation(order, new_state, user):
    # TODO(you) Task 2: raise SegregationError when new_state == "released"
    # and user is the person who created the order. See tests/test_your_tasks.py.
    return


def transition(order_id, new_state, user):
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order_id)
        check_segregation(order, new_state, user)
        _move(order, new_state, user)
        return order


def reserve_order(order_id, user):
    """Take stock and move to 'reserved' in ONE transaction."""
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order_id)
        if "reserved" not in TRANSITIONS[order.state]:
            raise InvalidTransition(f"{order.state} -> reserved is not allowed")
        lines = list(order.lines.all())
        ids = sorted({l.product_id for l in lines})
        # Lock products in a fixed order (by id) so two orders cannot deadlock.
        products = {p.id: p for p in Product.objects.select_for_update().filter(id__in=ids).order_by("id")}
        for l in lines:
            p = products[l.product_id]
            if p.stock < l.quantity:
                raise InsufficientStock(f"only {p.stock} of {p.sku} left")
            p.stock -= l.quantity
        for p in products.values():
            p.save(update_fields=["stock"])
        _move(order, "reserved", user)
        return order


def cancel_order(order_id, user):
    # TODO(you) Task 1: allow cancelling from quote/order/reserved.
    # If it was reserved, put the stock back. Paid orders must NOT be cancellable.
    raise NotImplementedError("Task 1: implement cancel_order")


def record_payment(receipt, order_id, amount):
    """Idempotent: calling twice with the same receipt records ONE payment.
    Returns (payment, created)."""
    try:
        with transaction.atomic():
            order = Order.objects.select_for_update().get(pk=order_id)
            existing = Payment.objects.filter(receipt=receipt).first()
            if existing:
                return existing, False
            # TODO(you) Task 3: raise AmountMismatch if amount != order.total
            payment = Payment.objects.create(receipt=receipt, order=order, amount=amount)
            _move(order, "paid", None)
            return payment, True
    except IntegrityError:
        # Another request won the race to insert this receipt. The UNIQUE constraint stopped us.
        return Payment.objects.get(receipt=receipt), False


def stale_reservations(hours):
    # TODO(you) Task 4: return orders in state "reserved" not updated for more than `hours`.
    # This is what a scheduled job will use later to escalate unpaid reservations.
    return Order.objects.none()
