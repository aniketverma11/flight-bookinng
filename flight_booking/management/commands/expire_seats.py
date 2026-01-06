from django.core.management.base import BaseCommand
from django.utils import timezone
from flight_booking.models import Booking, BookingState
from flight_booking.services import BookingStateManager

class Command(BaseCommand):
    help = 'Expires held seats that have timed out'

    def handle(self, *args, **options):
        now = timezone.now()
        expired_bookings = Booking.objects.filter(
            status=BookingState.SEAT_HELD,
            expires_at__lt=now
        )
        
        count = 0
        for booking in expired_bookings:
            try:
                BookingStateManager.transition(booking, BookingState.EXPIRED)
                count += 1
                self.stdout.write(f"Expired booking {booking.id}")
            except Exception as e:
                self.stderr.write(f"Error expiring booking {booking.id}: {e}")
        
        self.stdout.write(self.style.SUCCESS(f'Successfully expired {count} bookings'))
