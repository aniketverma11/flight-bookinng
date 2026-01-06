from django.core.management.base import BaseCommand
from flight_booking.models import Booking, BookingState, Refund, Payment
from flight_booking.services import BookingStateManager
from django.db import transaction

class Command(BaseCommand):
    help = 'Process refunds for cancelled confirmed bookings'

    def handle(self, *args, **options):
        # Find cancelled bookings that:
        # 1. Have a successful payment
        # 2. Do NOT have a refund record yet
        
        candidates = Booking.objects.filter(
            status=BookingState.CANCELLED,
            payment__is_successful=True,
            refund__isnull=True
        )
        
        count = 0
        for booking in candidates:
            try:
                with transaction.atomic():
                    Refund.objects.create(
                        booking=booking,
                        amount=booking.payment.amount
                    )
                    # We could update booking state to REFUNDED, or keep it CANCELLED?
                    # Prompt says: Booking -> REFUNDED.
                    
                    BookingStateManager.transition(booking, BookingState.REFUNDED)
                    count += 1
                    self.stdout.write(self.style.SUCCESS(f"Refunded booking {booking.id}"))
            except Exception as e:
                self.stderr.write(f"Error processing refund for {booking.id}: {e}")

        self.stdout.write(self.style.SUCCESS(f'Successfully processed {count} refunds'))
