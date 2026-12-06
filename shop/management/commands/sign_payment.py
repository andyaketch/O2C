import json, time
from django.conf import settings
from django.core.management.base import BaseCommand
from shop.webhooks import sign


class Command(BaseCommand):
    help = "Print a curl command that sends a correctly signed payment callback."

    def add_arguments(self, p):
        p.add_argument("--receipt", required=True)
        p.add_argument("--order", required=True, type=int)
        p.add_argument("--amount", required=True)

    def handle(self, *a, **o):
        body = json.dumps({"receipt": o["receipt"], "order_id": o["order"], "amount": o["amount"]})
        ts = str(int(time.time()))
        sig = sign(body.encode(), ts, settings.WEBHOOK_SECRET)
        self.stdout.write(
            f"curl -i -X POST http://127.0.0.1:8000/api/webhooks/payment/ "
            f"-H 'Content-Type: application/json' -H 'X-Timestamp: {ts}' -H 'X-Signature: {sig}' -d '{body}'")
