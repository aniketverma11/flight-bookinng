# Airline Ticket Booking System

A robust, concurrent backend for an airline ticket booking system built with Django and Django Rest Framework.

## Features
- **Concurrency Safety**: Prevents double bookings using row-level locking.
- **Strict State Management**: Enforces allowed transitions (e.g., `INITIATED` -> `SEAT_HELD` -> `CONFIRMED`).
- **Background Processing**: Handles seat expiry, mock payments, and refunds automatically.
- **REST API**: Clean, ViewSet-based API for bookings and seats.

## Prerequisites
- Python 3.10+
- Django 5.0+
- Django Rest Framework

## Quick Start

1.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

2.  **Apply Migrations**
    ```bash
    python manage.py migrate
    ```

3.  **Run the Server**
    ```bash
    python manage.py runserver
    ```

## Testing & Verification

### Running the Verification Script
A complete end-to-end test script is provided to verify concurrency, payments, and expiry logic.

```bash
python verify_system.py
```

### Manual API Testing

**1. Create a Booking**
`POST /api/bookings/`
```json
{
    "seat_id": 1
}
```

**2. Initiate Payment**
`PATCH /api/bookings/{id}/`
```json
{
    "status": "PAYMENT_PENDING"
}
```

**3. Cancel Booking**
`PATCH /api/bookings/{id}/`
```json
{
    "status": "CANCELLED"
}
```

## Background Services
To simulate the background workers, run the following management commands:

- **Expire Old Seats**:
    ```bash
    python manage.py expire_seats
    ```
- **Process Payments**:
    ```bash
    python manage.py process_mock_payments
    ```
- **Process Refunds**:
    ```bash
    python manage.py process_refunds
    ```
