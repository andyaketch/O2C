import pytest
from shop import services
from shop.models import Order, Product


def test_happy_path_and_event_log(make_order, clerk):
    o = make_order()
    services.transition(o.id, "order", clerk)
    services.reserve_order(o.id, clerk)
    services.record_payment("R1", o.id, o.total)
    for s in ("released", "dispatched", "invoiced"):
        services.transition(o.id, s, clerk)
    o.refresh_from_db()
    assert o.state == "invoiced"
    assert [e.to_state for e in o.events.all()] == [
        "order", "reserved", "paid", "released", "dispatched", "invoiced"]


def test_illegal_jump_rejected(make_order, clerk):
    o = make_order()
    with pytest.raises(services.InvalidTransition):
        services.transition(o.id, "paid", clerk)


def test_reserve_takes_stock(make_order, clerk, product):
    o = make_order(qty=3)
    services.transition(o.id, "order", clerk)
    services.reserve_order(o.id, clerk)
    product.refresh_from_db()
    assert product.stock == 7


def test_insufficient_stock_changes_nothing(make_order, clerk, product):
    o = make_order(qty=99)
    services.transition(o.id, "order", clerk)
    with pytest.raises(services.InsufficientStock):
        services.reserve_order(o.id, clerk)
    o.refresh_from_db(); product.refresh_from_db()
    assert o.state == "order" and product.stock == 10
