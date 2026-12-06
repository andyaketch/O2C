"""These FAIL until you implement the TODO(you) items in shop/services.py.
Run just these with:  pytest -k task -v"""
from datetime import timedelta
from decimal import Decimal
import pytest
from django.utils import timezone
from shop import services
from shop.models import Order, Payment


def reserved(make_order, clerk, qty=3):
    o = make_order(qty=qty)
    services.transition(o.id, "order", clerk)
    services.reserve_order(o.id, clerk)
    return o


def test_task1_cancel_reserved_restores_stock(make_order, clerk, product):
    o = reserved(make_order, clerk, qty=3)
    services.cancel_order(o.id, clerk)
    o.refresh_from_db(); product.refresh_from_db()
    assert o.state == "cancelled" and product.stock == 10


def test_task1_paid_order_cannot_be_cancelled(make_order, clerk):
    o = reserved(make_order, clerk)
    services.record_payment("P1", o.id, o.total)
    with pytest.raises(services.InvalidTransition):
        services.cancel_order(o.id, clerk)


def test_task2_creator_cannot_release_own_order(make_order, clerk, approver):
    o = reserved(make_order, clerk)
    services.record_payment("P2", o.id, o.total)
    with pytest.raises(services.SegregationError):
        services.transition(o.id, "released", clerk)
    services.transition(o.id, "released", approver)   # a different person may
    o.refresh_from_db()
    assert o.state == "released"


def test_task3_wrong_amount_rejected(make_order, clerk):
    o = reserved(make_order, clerk)           # total is 300.00
    with pytest.raises(services.AmountMismatch):
        services.record_payment("P3", o.id, Decimal("1.00"))
    o.refresh_from_db()
    assert Payment.objects.count() == 0 and o.state == "reserved"


def test_task4_finds_stale_reservations(make_order, clerk):
    old = reserved(make_order, clerk)
    fresh = reserved(make_order, clerk)
    Order.objects.filter(pk=old.pk).update(updated_at=timezone.now() - timedelta(hours=5))
    ids = [o.id for o in services.stale_reservations(hours=4)]
    assert ids == [old.id]
