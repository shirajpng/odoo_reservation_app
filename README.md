# Resource Booking — Odoo 19

## Overview

A standalone Odoo module that allows internal users to reserve shared resources, such as meeting rooms and equipment. The module focuses on preventing booking conflicts, managing resource availability, and automating the booking lifecycle.

## Features

- CRUD operations for resources and bookings.
- Overlapping booking prevention.
- Configurable opening hours, weekend availability and maximum booking duration.
- Booking lifecycle: Requested -> Confirmed -> Completed / Cancelled.
- Role-based access control for employees and booking managers.
- Calendar integration for confirmed bookings.
- Chatter integration for booking history and communication.
- Automated reminders before bookings start.
- Automatic cancellation of unconfirmed bookings five minutes after their start time.
- Automatic completion of expired confirmed bookings.

## Technology Stack

- Odoo 19 Community Edition
- Python
- PostgreSQL
- XML and CSV
- Docker Compose

## Design Decisions

| Decision | Reason |
|---|---|
| Separate Resource and Booking models | Maintains a clear separation of individual data and avoids redundancy. |
| One resource per booking | Simplifies resource allocation and conflict detection. |
| Requested and confirmed bookings block availability | Prevents overlapping reservations for the same resource. |
| Manual confirmation | Provides users and managers with control over actions. |
| Five-minute confirmation grace period | Prevents unconfirmed requests from unnecessarily blocking new booking requests. |
| Backend validation | Enforces business rules independently of the user interface. |
| Role-based access control | Protects booking records and restricts administrative operations. |
| Native Odoo views | Maintains a consistent user experience without unnecessary frontend development. |
| Calendar and Chatter integration | Reuses existing Odoo functionality instead of developing duplicate scheduling and messaging systems. |
| Scheduled actions | Reduces repetitive administrative work. |

## Simplifications and Trade-offs

- **Individual resources:** Quantity-based reservations were intentionally excluded to avoid complex capacity calculations. Multiple identical items are represented as separate resources.
- **Availability:** Resources use a single daily availability window with optional weekend access. Multiple daily windows, holidays and overnight bookings are not supported.
- **Timezone:** Availability validation uses the Asia/Bangkok timezone for simplicity.
- **Calendar synchronization:** Integration is one-way from Booking to Calendar. The Booking module remains the source of truth.
- **Scheduled actions:** Automation runs periodically rather than in real time, so execution may be slightly delayed.
- **Attendance tracking:** Automatic completion indicates that the reservation period has ended, not that physical attendance has been verified.

## Installation

1. Clone the repository.
2. Configure the environment variables and Odoo configuration.
3. Start the containers:

   ```bash
   docker compose up -d
   ```

4. Open `http://localhost:8069`.
5. Create the `booking_db` database.
6. Activate developer mode and update the Apps List.
7. Install the Book Resources module.
8. Assign the Booking Manager group to authorized users.

## Project Structure

```text
addons/resource_booking/
|__ data/
|__ models/
|__ security/
|__ views/
|__ __init__.py
|__ __manifest__.py
```

## Testing

Manual testing were implemented for following:
- CRUD operation tests.
- Model Validation tests.
- Overlapping time.
- Access control test.
- Calender update test.
- Chatters feature test.
- Cron test. (Automatic and Manual both tested)

Automated tests were implemented using Odoo's TransactionCase framework in tests/test_booking.py.

The test suite covers:
- Successful creation of valid bookings.
- Rejection of invalid booking time ranges.
- Prevention of overlapping bookings for the same resource.

Tests are executed in a separate PostgreSQL database (booking_test_db) to avoid affecting development data.

To run the automated tests:
```
docker compose stop odoo
docker compose run --rm odoo odoo -d booking_test_db -u resource_booking --test-enable --test-tags /resource_booking --stop-after-init --no-http
docker compose up -d odoo
```

## Future Improvements

- Two-way Calendar synchronization.
- Resource-specific automatic approval.
- Alternative time-slot suggestions.
- Multiple availability windows and holiday schedules.
- Resource utilization reports.
- AI-powered natural-language booking.

## Conclusion

The project prioritizes correctness, simplicity, maintainability and native Odoo integration over unnecessary complexity. Its modular structure allows additional features to be introduced without redesigning the core booking system.
