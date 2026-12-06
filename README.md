# Order-to-Cash API (starter slice: tutorial modules 1 to 4)

A working Django + DRF + PostgreSQL project. Everything runs as given.
Four things are left for **you** to build, each guarded by a test that stays red until you do it.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
docker compose up -d                                   # starts PostgreSQL
python manage.py migrate
python manage.py seed                                  # demo users, tokens, products
python manage.py runserver
```

**The connection part is yours:** open `.env` and set the Postgres values (the defaults match
`docker-compose.yml`). Use your own server instead of Docker if you prefer; only `.env` changes.
No Docker yet? Set `USE_SQLITE=1` in `.env` to start, but the race tests will skip.

## Try the flow (use a token printed by `seed`)

```bash
H="Authorization: Token <clerk-token>"
curl -X POST localhost:8000/api/orders/ -H "$H" -H 'Content-Type: application/json' \
  -d '{"customer":"Acme","lines":[{"product":1,"quantity":2}]}'
curl -X POST localhost:8000/api/orders/1/confirm/ -H "$H"      # quote -> order
curl -X POST localhost:8000/api/orders/1/reserve/ -H "$H"      # order -> reserved (stock taken)
python manage.py sign_payment --receipt QGH1 --order 1 --amount 200   # prints a signed curl
# run that curl twice: first 201, second 200 with "duplicate": true
curl -X POST localhost:8000/api/orders/1/advance/ -H "$H" -H 'Content-Type: application/json' -d '{"to":"released"}'
```

Also browse `http://localhost:8000/api/` and create an admin with `python manage.py createsuperuser`.

## Where to read (in this order)
1. `shop/models.py` : tables and the database CHECK constraints
2. `shop/services.py` : **all business rules**. The state machine, locked reservation, idempotent payment
3. `shop/webhooks.py` and `shop/views.py` : signature check, replay protection, thin views
4. `shop/tests/` : what "correct" means, including real concurrency races

## Your four tasks (all in `shop/services.py`)
Run `pytest -k task -v` to see them fail, then make them pass one at a time.

| Task | What to build |
|------|---------------|
| 1 | `cancel_order`: allowed from quote/order/reserved, restores stock if reserved, never from paid. Edit `TRANSITIONS` too. |
| 2 | `check_segregation`: the creator of an order may not move it to `released`. |
| 3 | Reject a payment whose amount differs from `order.total` (`AmountMismatch`), saving nothing. |
| 4 | `stale_reservations(hours)`: orders stuck in `reserved` too long (a Celery job will use this later). |

Run everything: `pytest -v`. Run only what should already be green: `pytest -k "not task"`.

## Experiments worth doing
- In `reserve_order`, delete `.select_for_update()` and run `pytest shop/tests/test_concurrency.py`. Watch it fail.
- Remove `unique=True` from `Payment.receipt` and the `IntegrityError` safety net, then run the concurrent duplicate test.
- Change `WEBHOOK_SECRET` in `.env` and watch the signed curl get 401.

## Notes
- The webhook uses a generic HMAC scheme (timestamp + body). Safaricom Daraja callbacks work differently
  (as far as I know they are not signed this way), so in module 4 you adapt `shop/webhooks.py` and the
  payload parsing to the real Daraja format and protect that endpoint accordingly.
- Not included yet: Celery/Redis, audit hash chain, adapters, retrieval AI. They build on this slice.
