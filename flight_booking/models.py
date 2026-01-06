from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Flight(models.Model):
    flight_number = models.CharField(max_length=50, unique=True)
    departure_time = models.DateTimeField()
    destination = models.CharField(max_length=100)
    # Simple pricing to facilitate payment logic
    price = models.DecimalField(max_digits=10, decimal_places=2, default=100.00)

    def __str__(self):
        return f"{self.flight_number} to {self.destination}"


class Seat(models.Model):
    flight = models.ForeignKey(Flight, on_delete=models.CASCADE, related_name="seats")
    seat_number = models.CharField(max_length=10)
    # is_reserved helps for quick checks but truth source is Booking table + Lock
    is_reserved = models.BooleanField(default=False)

    class Meta:
        unique_together = ("flight", "seat_number")

    def __str__(self):
        return f"{self.seat_number} ({self.flight.flight_number})"


class BookingState(models.TextChoices):
    INITIATED = "INITIATED", "Initiated"
    SEAT_HELD = "SEAT_HELD", "Seat Held"
    PAYMENT_PENDING = "PAYMENT_PENDING", "Payment Pending"
    CONFIRMED = "CONFIRMED", "Confirmed"
    CANCELLED = "CANCELLED", "Cancelled"
    EXPIRED = "EXPIRED", "Expired"
    REFUNDED = "REFUNDED", "Refunded"


class Booking(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="bookings")
    seat = models.ForeignKey(Seat, on_delete=models.CASCADE, related_name="bookings")
    status = models.CharField(
        max_length=20, choices=BookingState.choices, default=BookingState.INITIATED
    )
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    # Track the price locked at booking time
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    def __str__(self):
        return f"Booking {self.id} for {self.seat}"


class Payment(models.Model):
    booking = models.OneToOneField(
        Booking, on_delete=models.CASCADE, related_name="payment"
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    transaction_id = models.CharField(max_length=100, unique=True)
    paid_at = models.DateTimeField(auto_now_add=True)
    is_successful = models.BooleanField(default=False)

    def __str__(self):
        return f"Payment {self.transaction_id}"


class Refund(models.Model):
    booking = models.OneToOneField(
        Booking, on_delete=models.CASCADE, related_name="refund"
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    processed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Refund for Booking {self.booking.id}"
