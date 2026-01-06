from rest_framework import serializers
from .models import Flight, Seat, Booking, BookingState
from .services import BookingService, BookingStateManager
from rest_framework.exceptions import ValidationError


class FlightSerializer(serializers.ModelSerializer):
    class Meta:
        model = Flight
        fields = "__all__"


class SeatSerializer(serializers.ModelSerializer):
    class Meta:
        model = Seat
        fields = ["id", "seat_number", "is_reserved", "flight"]


class BookingSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "user",
            "seat",
            "status",
            "status_display",
            "created_at",
            "expires_at",
            "amount",
        ]


class BookingCreateSerializer(serializers.Serializer):
    seat_id = serializers.IntegerField()

    def validate_seat_id(self, value):
        if not Seat.objects.filter(id=value).exists():
            raise serializers.ValidationError("Seat does not exist.")
        return value

    def create(self, validated_data):
        user = self.context["request"].user
        seat_id = validated_data["seat_id"]
        seat = Seat.objects.get(id=seat_id)

        try:
            booking = BookingService.create_booking(user, seat)
        except ValidationError as e:
            raise serializers.ValidationError(e.detail)
        except Exception as e:
            raise serializers.ValidationError(str(e))

        return booking


class BookingUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=BookingState.choices)

    def update(self, instance, validated_data):
        new_status = validated_data["status"]

        try:
            if new_status == BookingState.PAYMENT_PENDING:
                BookingService.request_payment(instance)
            elif new_status == BookingState.CANCELLED:
                BookingService.cancel_booking(instance)
            else:
                # Fallback for other transitions if allowed by StateManager (e.g. for testing)
                # But strictly, prompt says: "Invalid state transition blocked by State Manager"
                # If the user tries to set CONFIRMED manually, it should probably fail if we strictly control it.
                # However, for now, let's use the explicit service methods where defined, and generic for others?
                # User prompted: "Prevent invalid state transitions".
                # If we allow generic transition via API, we bypass the "Event Flow".
                # Event flow: API request -> Created. Payment Attempt -> Payment Service.
                # So user can only trigger Creation and Payment Init, and Cancellation.
                # User cannot trigger CONFIRMED directly.

                if new_status not in [
                    BookingState.PAYMENT_PENDING,
                    BookingState.CANCELLED,
                ]:
                    raise serializers.ValidationError(
                        f"Manual transition to {new_status} is not allowed."
                    )

        except ValidationError as e:
            raise serializers.ValidationError(e.detail)

        instance.refresh_from_db()
        return instance
