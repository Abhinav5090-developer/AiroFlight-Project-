# Airo backend — continuation source pack
This is an additive starter, NOT a complete copy of the current backend. Existing accounts, adminpanel, dashboard, config, models, serializers, migrations and updated views must be retained. The reference snapshot is the uploaded earlier flights/views.py; it predates the aircraft fixes. Do not overwrite your working views with it.

## Installation (Windows PowerShell)
1. Back up your working database and source; commit existing code. In C:\Users\MY PC\AiroProject\backend, activate the existing venv if needed.
2. Copy the bookings folder into backend/ (if that app already exists, compare instead of overwriting).
3. Append Passenger from flights_additions/passenger_model.py to flights/models.py only if not already defined. Retain the earlier Passenger model if it matches.
4. Add 'bookings.apps.BookingsConfig' to INSTALLED_APPS in config/settings.py. For local testing ONLY add AIRO_ENABLE_DEMO_PAYMENT = True. Leave false/unset for deployment.
5. In config/urls.py add path('api/travel/', include('bookings.urls')), and path('api/admin/', include('bookings.admin_urls')), alongside existing includes. Do not remove existing paths.
6. Run python manage.py makemigrations flights bookings; python manage.py migrate; python manage.py check; python manage.py test bookings; python manage.py runserver.

## Customer API tests (same customer JWT)
Base http://127.0.0.1:8000/api/travel/
- POST passengers/ with {"first_name":"Test","last_name":"Passenger","date_of_birth":"2000-01-01","gender":"male","nationality":"Indian","passport_number":"TEST1234","passport_expiry":"2030-01-01"}; dummy data only. 201. GET passengers/; PATCH passengers/<id>/; DELETE passengers/<id>/.
- POST cart/ with {"fare":1,"quantity":1} using an available future flight. Obtain actual cart ID. If duplicate, use existing cart ID and PATCH quantity 1.
- POST bookings/ with {"cart_item": ACTUAL_CART_ID, "passenger_ids":[ACTUAL_PASSENGER_ID]}. Replace placeholders with numbers. 201; hold one seat for 15 minutes (or until departure), cart removed. Record booking ID. Check reserved increases by 1.
- GET bookings/ and bookings/<id>/; other customer's ID should yield 404.
- POST bookings/<id>/cancel/ without body; 200; pending seat hold released. Repeat should reject.
- Recreate cart and booking; POST bookings/<id>/demo-payment/ without body only with DEBUG and demo flag enabled; 200. Simulated confirmation, no money collected. GET bookings/<id>/ticket/ returns JSON demo ticket, NOT actual airline PNR or PDF.
- Admin JWT: GET /api/admin/bookings/ and /api/admin/bookings/<id>/.
- Run python manage.py expire_bookings periodically (e.g. once per minute via deployment scheduler) to release expired unpaid holds. Until run, expired holds may temporarily reduce availability. No scheduler is configured by this pack.

## Known limitations and required production work
- Python syntax checked only, not executed against Django or the user's database. Validate model names, settings, migrations and tests locally. PostgreSQL recommended for real concurrent booking; SQLite may return lock errors. Integration and concurrent reservation tests still required.
- Real payment gateway order creation, signature/webhook verification, payment idempotency/reconciliation, actual refunds, paid booking cancellation policy, flight change/cancellation workflows, fare/admin inventory coordination, encryption/retention of travel documents, taxes/currency, destination-specific travel document rules, actual airline ticketing and seat assignments not implemented. Demo confirmation must never be enabled in production.
- Existing flight/fare admin operations must be audited to prevent invalidation of active holds/confirmed bookings and price or capacity inconsistencies. Booking holds reserve class capacity, not physical seat numbers. Reference is application-generated, not airline PNR.
- Snapshot retains passenger details for booking history. Sensitive data requires access controls, retention policy and encryption at rest in production.
- For an exact full backend archive, supply current source-only backend folder (no .env, secrets, DB, media, venv or private keys). Do not replace working source with guessed code.
