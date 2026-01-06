from django.core.management.base import BaseCommand
from flight_booking.models import Booking, BookingState, Payment
from flight_booking.services import BookingStateManager
import random
import uuid


class Command(BaseCommand):
    help = "Process pending payments (Mock)"

    def handle(self, *args, **options):
        pending_bookings = Booking.objects.filter(status=BookingState.PAYMENT_PENDING)

        if not pending_bookings.exists():
            self.stdout.write("No pending payments.")
            return

        for booking in pending_bookings:
            # Simulate processing
            # 80% Success rate
            success = random.random() < 0.8

            if success:
                # Create Payment record
                Payment.objects.create(
                    booking=booking,
                    amount=booking.amount,
                    transaction_id=str(uuid.uuid4()),
                    is_successful=True,
                )
                BookingStateManager.transition(booking, BookingState.CONFIRMED)
                self.stdout.write(self.style.SUCCESS(f"Booking {booking.id} CONFIRMED"))
            else:
                Payment.objects.create(
                    booking=booking,
                    amount=booking.amount,
                    transaction_id=str(uuid.uuid4()),
                    is_successful=False,
                )
                BookingStateManager.transition(booking, BookingState.CANCELLED)
                self.stdout.write(
                    self.style.WARNING(f"Booking {booking.id} FAILED payment")
                )
