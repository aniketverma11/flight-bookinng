from django.db import transaction
from django.utils import timezone
from .models import Booking, BookingState, Seat
from rest_framework.exceptions import ValidationError
import logging

logger = logging.getLogger(__name__)


class BookingStateManager:
    """
    Centralized State Management.
    Knows allowed next states and rejects invalid transitions.
    """

    TRANSITIONS = {
        BookingState.INITIATED: {BookingState.SEAT_HELD},
        BookingState.SEAT_HELD: {BookingState.PAYMENT_PENDING, BookingState.EXPIRED},
        BookingState.PAYMENT_PENDING: {
            BookingState.CONFIRMED,
            BookingState.CANCELLED,
        },  # User might cancel or payment fails
        BookingState.CONFIRMED: {BookingState.CANCELLED},
        BookingState.CANCELLED: {BookingState.REFUNDED},
        BookingState.EXPIRED: set(),
        BookingState.REFUNDED: set(),
    }

    @classmethod
    def can_transition(cls, current_state, new_state):
        return new_state in cls.TRANSITIONS.get(current_state, set())

    @classmethod
    def transition(cls, booking, new_state):
        if not cls.can_transition(
            BookingState(booking.status), BookingState(new_state)
        ):
            raise ValidationError(
                f"Invalid state transition from {booking.status} to {new_state}"
            )

        old_state = booking.status
        booking.status = new_state
        booking.save()

        logger.info(
            f"Booking {booking.id} transitioned from {old_state} to {new_state}"
        )
        return booking


class BookingService:
    @staticmethod
    @transaction.atomic
    def create_booking(user, seat):
        """
        Creates a booking with safe concurrency control.
        """
        # 1. Lock the seat to prevent race conditions
        # We need to lock the seat to check for existing bookings safely
        seat_locked = Seat.objects.select_for_update().get(id=seat.id)

        # 2. Check for active bookings
        active_states = [
            BookingState.SEAT_HELD,
            BookingState.PAYMENT_PENDING,
            BookingState.CONFIRMED,
        ]
        if Booking.objects.filter(seat=seat_locked, status__in=active_states).exists():
            raise ValidationError("Seat is already booked or currently held.")

        # 3. Create Booking (INITIATED)
        booking = Booking.objects.create(
            user=user,
            seat=seat_locked,
            status=BookingState.INITIATED,
            amount=seat_locked.flight.price,
        )

        # 4. Transition to SEAT_HELD and set expiry
        BookingStateManager.transition(booking, BookingState.SEAT_HELD)

        # Set 15 minute expiry (standard hold time)
        booking.expires_at = timezone.now() + timezone.timedelta(minutes=15)
        booking.save()

        return booking

    @staticmethod
    @transaction.atomic
    def request_payment(booking):
        """
        User initiates payment. Transition to PAYMENT_PENDING.
        """
        booking = Booking.objects.select_for_update().get(id=booking.id)
        BookingStateManager.transition(booking, BookingState.PAYMENT_PENDING)
        return booking

    @staticmethod
    @transaction.atomic
    def cancel_booking(booking):
        """
        User cancels booking.
        """
        booking = Booking.objects.select_for_update().get(id=booking.id)
        # If confirmed, it will go to CANCELLED.
        # If SEAT_HELD, it will go to EXPIRED usually, but CANCELLED is fine too if user explicitly cancels.
        # We need to respect the TRANSITIONS map.

        # Checks if we can cancel
        # If state is SEAT_HELD, we need to allow cancellation?
        # Our map says SEAT_HELD -> EXPIRED/PAYMENT_PENDING.
        # Adding SEAT_HELD -> CANCELLED to safely allow user cancellation?
        # The prompt says: "Cancellation by User: Only allowed if CONFIRMED".
        # Okay, so strict. If SEAT_HELD, they just let it expire or "Abandon"?
        # But "Failure -> CANCELLED + seat unlocked" in payment.
        # "User initiates payment ... Failure -> CANCELLED"

        # Let's strictly follow the provided map in code, but I might need to update it if the rules imply more flexibility.
        # "Cancellation by User: Only allowed if CONFIRMED" -> Booking -> CANCELLED.

        BookingStateManager.transition(booking, BookingState.CANCELLED)
        return booking
