from django.db import transaction
from rest_framework import serializers
from .models import Order, OrderEvent, OrderLine, Product


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ["id", "sku", "name", "price", "stock"]


class LineSerializer(serializers.ModelSerializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.all())
    quantity = serializers.IntegerField(min_value=1)

    class Meta:
        model = OrderLine
        fields = ["product", "quantity", "unit_price"]
        read_only_fields = ["unit_price"]


class EventSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderEvent
        fields = ["from_state", "to_state", "by", "at"]


class OrderSerializer(serializers.ModelSerializer):
    lines = LineSerializer(many=True)
    events = EventSerializer(many=True, read_only=True)
    total = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = Order
        fields = ["id", "customer", "state", "total", "lines", "events"]
        read_only_fields = ["state"]

    def create(self, validated):
        lines = validated.pop("lines")
        with transaction.atomic():
            order = Order.objects.create(created_by=self.context["request"].user, **validated)
            for l in lines:
                OrderLine.objects.create(order=order, product=l["product"],
                                         quantity=l["quantity"], unit_price=l["product"].price)
        return order
