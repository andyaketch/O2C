from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import OrderViewSet, PaymentWebhook, ProductViewSet

router = DefaultRouter()
router.register("products", ProductViewSet)
router.register("orders", OrderViewSet)

urlpatterns = router.urls + [path("webhooks/payment/", PaymentWebhook.as_view())]
