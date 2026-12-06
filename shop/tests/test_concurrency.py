"""Real races. These need PostgreSQL (SQLite does not do row locks), so they skip on SQLite."""
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import pytest
from django.contrib.auth.models import User
from django.db import connection
from shop import services
from shop.models import Order, OrderLine, Payment, Product


def need_postgres():
    if connection.vendor != "postgresql":
        pytest.skip("needs PostgreSQL")


def run_parallel(fn, args_list):
    def wrapped(a):
        try:
            return fn(*a)
        except Exception as e:
            return e
        finally:
            connection.close()
    with ThreadPoolExecutor(max_workers=len(args_list)) as ex:
        return list(ex.map(wrapped, args_list))


@pytest.mark.django_db(transaction=True)
def test_no_overselling():
    need_postgres()
    user = User.objects.create_user("u")
    p = Product.objects.create(sku="R", name="R", price=Decimal("10"), stock=5)
    ids = []
    for _ in range(12):
        o = Order.objects.create(customer="c", created_by=user, state="order")
        OrderLine.objects.create(order=o, product=p, quantity=1, unit_price=p.price)
        ids.append(o.id)
    results = run_parallel(services.reserve_order, [(i, user) for i in ids])
    p.refresh_from_db()
    ok = [r for r in results if isinstance(r, Order)]
    assert len(ok) == 5 and p.stock == 0


@pytest.mark.django_db(transaction=True)
def test_concurrent_duplicate_payment():
    need_postgres()
    user = User.objects.create_user("u")
    p = Product.objects.create(sku="R", name="R", price=Decimal("10"), stock=5)
    o = Order.objects.create(customer="c", created_by=user, state="order")
    OrderLine.objects.create(order=o, product=p, quantity=1, unit_price=p.price)
    services.reserve_order(o.id, user)
    results = run_parallel(services.record_payment, [("SAME", o.id, Decimal("10"))] * 8)
    assert not [r for r in results if isinstance(r, Exception)]
    assert Payment.objects.count() == 1
