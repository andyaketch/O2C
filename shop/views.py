import json
from decimal import Decimal, InvalidOperation

from django.conf import settings
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .models import Order, Product
from .serializers import OrderSerializer, ProductSerializer
from .webhooks import verify

ERRORS = {
    services.InvalidTransition: 409, services.InsufficientStock: 409,
    services.SegregationError: 403, services.AmountMismatch: 422,
}
# "reserved" and "paid" are NOT here: they only happen via reserve (stock) and the webhook (money).
ADVANCE_ALLOWED = {"released", "dispatched", "invoiced"}


def run(fn, *args):
    try:
        return Response(OrderSerializer(fn(*args)).data)
    except tuple(ERRORS) as e:
        return Response({"error": str(e)}, status=ERRORS[type(e)])


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.order_by("id")
    serializer_class = ProductSerializer


class OrderViewSet(mixins.CreateModelMixin, mixins.ListModelMixin,
                   mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = Order.objects.order_by("-id").prefetch_related("lines", "events")
    serializer_class = OrderSerializer

    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        return run(services.transition, pk, "order", request.user)

    @action(detail=True, methods=["post"])
    def reserve(self, request, pk=None):
        return run(services.reserve_order, pk, request.user)

    @action(detail=True, methods=["post"])
    def advance(self, request, pk=None):
        to = request.data.get("to")
        if to not in ADVANCE_ALLOWED:
            return Response({"error": f"'to' must be one of {sorted(ADVANCE_ALLOWED)}"}, status=400)
        return run(services.transition, pk, to, request.user)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return run(services.cancel_order, pk, request.user)


class PaymentWebhook(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        raw = request.body   # read the RAW body: the signature is over exact bytes
        ok = verify(raw, request.headers.get("X-Timestamp"), request.headers.get("X-Signature"),
                    settings.WEBHOOK_SECRET)
        if not ok:
            return Response({"error": "bad signature or stale timestamp"}, status=401)
        try:
            data = json.loads(raw)
            receipt, order_id, amount = data["receipt"], int(data["order_id"]), Decimal(str(data["amount"]))
        except (ValueError, KeyError, InvalidOperation):
            return Response({"error": "expected receipt, order_id, amount"}, status=400)
        try:
            payment, created = services.record_payment(receipt, order_id, amount)
        except Order.DoesNotExist:
            return Response({"error": "unknown order"}, status=404)
        except tuple(ERRORS) as e:
            return Response({"error": str(e)}, status=ERRORS[type(e)])
        # Duplicate => still 200, so the sender stops retrying.
        return Response({"receipt": payment.receipt, "duplicate": not created},
                        status=201 if created else 200)
