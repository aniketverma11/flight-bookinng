import os
import django
import sys

# Add project root to path
sys.path.append("/home/aniket/aniket/eleven-group-assignment")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth.models import User
from flight_booking.models import Flight, Seat, Booking, BookingState
from rest_framework.test import APIClient
from django.utils import timezone
from django.core.management import call_command


def run_verification():
    # 1. Setup Data
    print("Setting up data...")
    user, _ = User.objects.get_or_create(username="testuser")
    if not user.password:
        user.set_password("password")
        user.save()

    flight, _ = Flight.objects.get_or_create(
        flight_number="FL001",
        defaults={
            "departure_time": timezone.now() + timezone.timedelta(days=1),
            "destination": "NYC",
        },
    )
    seat, _ = Seat.objects.get_or_create(flight=flight, seat_number="1A")

    # Clear existing bookings for this seat
    Booking.objects.filter(seat=seat).delete()

    client = APIClient()
    client.force_authenticate(user=user)

    # 2. Test Booking Creation
    print("\n--- Test Booking Creation ---")
    response = client.post("/api/bookings/", {"seat_id": seat.id}, format="json")
    if response.status_code == 201:
        print("SUCCESS: Booking created.")
        booking_id = response.data["id"]
    else:
        print(f"FAILED: {response.status_code}")
        print(response.data)
        return

    # Verify State
    booking = Booking.objects.get(id=booking_id)
    print(f"Current State: {booking.status} (Expected: SEAT_HELD)")

    # 3. Test Double Booking Prevention
    print("\n--- Test Double Booking Prevention ---")
    response = client.post("/api/bookings/", {"seat_id": seat.id}, format="json")
    if response.status_code == 400:
        print("SUCCESS: Double booking prevented.")
    else:
        print(f"FAILED: Expected 400, got {response.status_code}")

    # 4. Test Payment Request
    print("\n--- Test Payment Request ---")
    response = client.patch(
        f"/api/bookings/{booking_id}/", {"status": "PAYMENT_PENDING"}, format="json"
    )
    if response.status_code == 200:
        print("SUCCESS: Transitioned to PAYMENT_PENDING")
    else:
        print(f"FAILED: {response.status_code}")
        print(response.data)

    # 5. Test Background Payment Processing
    print("\n--- Test Mock Payment Service ---")
    # We might need to run this multiple times or force success in mock if possible, but random is okay
    call_command("process_mock_payments")
    booking.refresh_from_db()
    print(f"Post-Payment State: {booking.status}")

    if booking.status == BookingState.CONFIRMED:
        print("Booking CONFIRMED. Now testing Cancellation.")
        # 6. Test Cancellation
        response = client.patch(
            f"/api/bookings/{booking_id}/", {"status": "CANCELLED"}, format="json"
        )
        if response.status_code == 200:
            print("SUCCESS: Booking Cancelled.")

            # 7. Test Refund
            print("\n--- Test Refund Service ---")
            call_command("process_refunds")
            booking.refresh_from_db()
            print(f"Post-Refund State: {booking.status}")
            if booking.status == BookingState.REFUNDED:
                print("SUCCESS: Booking Refunded.")
        else:
            print(f"FAILED to cancel: {response.data}")

    elif booking.status == BookingState.CANCELLED:
        print("Booking Payment FAILED (Mock behavior).")

    print("\n--- Test Expiry ---")
    # Create another booking
    seat2, _ = Seat.objects.get_or_create(flight=flight, seat_number="1B")
    Booking.objects.filter(seat=seat2).delete()

    res = client.post("/api/bookings/", {"seat_id": seat2.id})
    if res.status_code == 201:
        b2_id = res.data["id"]
        # fast forward expiry
        b2 = Booking.objects.get(id=b2_id)
        b2.expires_at = timezone.now() - timezone.timedelta(minutes=1)
        b2.save()

        call_command("expire_seats")
        b2.refresh_from_db()
        print(f"Expired Booking State: {b2.status}")
    else:
        print("Failed to create second booking for expiry test")


if __name__ == "__main__":
    run_verification()
