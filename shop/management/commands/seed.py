from decimal import Decimal
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from rest_framework.authtoken.models import Token
from shop.models import Product


class Command(BaseCommand):
    help = "Create demo users, tokens and products."

    def handle(self, *a, **k):
        for name in ("clerk", "approver"):
            u, _ = User.objects.get_or_create(username=name)
            u.set_password("pass1234"); u.save()
            t, _ = Token.objects.get_or_create(user=u)
            self.stdout.write(f"{name}: token {t.key}")
        for sku, nm, price, stock in [("A1", "Widget", "100.00", 10), ("B2", "Gadget", "250.00", 5)]:
            Product.objects.update_or_create(sku=sku, defaults=dict(name=nm, price=Decimal(price), stock=stock))
        self.stdout.write("Seeded products A1 (stock 10) and B2 (stock 5).")
