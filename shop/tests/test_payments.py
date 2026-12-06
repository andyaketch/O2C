import json, time
import pytest
from django.conf import settings
from shop import services
from shop.models import Payment
from shop.webhooks import sign


def reserved_order(make_order, clerk):
    o = make_order()
    services.transition(o.id, "order", clerk)
    services.reserve_order(o.id, clerk)
    return o


def post(client, body, ts=None, secret=None):
    raw = json.dumps(body)
    ts = ts or str(int(time.time()))
    sig = sign(raw.encode(), ts, secret or settings.WEBHOOK_SECRET)
    return client.post("/api/webhooks/payment/", data=raw, content_type="application/json",
                       HTTP_X_TIMESTAMP=ts, HTTP_X_SIGNATURE=sig)


def test_duplicate_callback_records_once(make_order, clerk):
    o = reserved_order(make_order, clerk)
    _, first = services.record_payment("R1", o.id, o.total)
    _, second = services.record_payment("R1", o.id, o.total)
    assert (first, second) == (True, False)
    assert Payment.objects.count() == 1


def test_webhook_created_then_duplicate(client, make_order, clerk):
    o = reserved_order(make_order, clerk)
    body = {"receipt": "QGH1", "order_id": o.id, "amount": "300.00"}
    assert post(client, body).status_code == 201
    assert post(client, body).status_code == 200
    assert Payment.objects.count() == 1


def test_bad_signature_rejected(client, make_order, clerk):
    o = reserved_order(make_order, clerk)
    r = post(client, {"receipt": "X", "order_id": o.id, "amount": "300"}, secret="wrong")
    assert r.status_code == 401 and Payment.objects.count() == 0


def test_old_timestamp_rejected(client, make_order, clerk):
    o = reserved_order(make_order, clerk)
    old = str(int(time.time()) - 3600)
    r = post(client, {"receipt": "X", "order_id": o.id, "amount": "300"}, ts=old)
    assert r.status_code == 401
