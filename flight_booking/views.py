from rest_framework import viewsets, status
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from .models import Booking, Seat
from .serializers import (
    BookingSerializer,
    BookingCreateSerializer,
    BookingUpdateSerializer,
    SeatSerializer,
)
from rest_framework.permissions import IsAuthenticated


class SeatViewSet(viewsets.ViewSet):
    """
    ViewSet for listing and retrieving seats.
    """

    permission_classes = [IsAuthenticated]

    def list(self, request):
        queryset = Seat.objects.all()
        flight_id = request.query_params.get("flight_id")
        if flight_id:
            queryset = queryset.filter(flight_id=flight_id)

        serializer = SeatSerializer(queryset, many=True)
        return Response(serializer.data)

    def retrieve(self, request, pk=None):
        seat = get_object_or_404(Seat, pk=pk)
        serializer = SeatSerializer(seat)
        return Response(serializer.data)


class BookingViewSet(viewsets.ViewSet):
    """
    ViewSet for managing bookings.
    Explicitly defined methods without Mixins.
    """

    permission_classes = [IsAuthenticated]

    def list(self, request):
        queryset = Booking.objects.filter(user=request.user)
        serializer = BookingSerializer(queryset, many=True)
        return Response(serializer.data)

    def create(self, request):
        serializer = BookingCreateSerializer(
            data=request.data, context={"request": request}
        )
        if serializer.is_valid():
            booking = serializer.save()
            # Return the full booking object
            response_serializer = BookingSerializer(booking)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def retrieve(self, request, pk=None):
        queryset = Booking.objects.filter(user=request.user)
        booking = get_object_or_404(queryset, pk=pk)
        serializer = BookingSerializer(booking)
        return Response(serializer.data)

    def update(self, request, pk=None):
        """
        Handle updates (primarily state transitions).
        """
        queryset = Booking.objects.filter(user=request.user)
        booking = get_object_or_404(queryset, pk=pk)

        # Determine if partial
        partial = request.method == "PATCH"

        serializer = BookingUpdateSerializer(
            booking, data=request.data, partial=partial
        )
        if serializer.is_valid():
            booking = serializer.save()
            response_serializer = BookingSerializer(booking)
            return Response(response_serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, pk=None):
        return self.update(request, pk)
