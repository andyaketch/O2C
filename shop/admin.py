from django.contrib import admin
from .models import Order, OrderEvent, OrderLine, Payment, Product

for m in (Product, Order, OrderLine, OrderEvent, Payment):
    admin.site.register(m)
