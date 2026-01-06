from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import BookingViewSet, SeatViewSet

router = DefaultRouter()
router.register(r"bookings", BookingViewSet, basename="booking")
router.register(r"seats", SeatViewSet, basename="seat")

urlpatterns = [
    path("", include(router.urls)),
]
