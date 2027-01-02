
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from flights.models import (
    Airport,
    Airline,
    Aircraft,
    Flight,
    FlightFare,
)


# -------------------------
# AIRPORT DATA
# -------------------------

airports_data = [
    ("COK", "Cochin International Airport", "Kochi", "India"),
    ("DXB", "Dubai International Airport", "Dubai", "UAE"),
    ("DEL", "Indira Gandhi International Airport", "Delhi", "India"),
    ("BOM", "Chhatrapati Shivaji Maharaj International Airport", "Mumbai", "India"),
    ("BLR", "Kempegowda International Airport", "Bengaluru", "India"),
    ("MAA", "Chennai International Airport", "Chennai", "India"),
    ("HYD", "Rajiv Gandhi International Airport", "Hyderabad", "India"),
    ("TRV", "Thiruvananthapuram International Airport", "Thiruvananthapuram", "India"),
    ("CCJ", "Calicut International Airport", "Kozhikode", "India"),
    ("CNN", "Kannur International Airport", "Kannur", "India"),
    ("DOH", "Hamad International Airport", "Doha", "Qatar"),
    ("AUH", "Zayed International Airport", "Abu Dhabi", "UAE"),
    ("SIN", "Changi Airport", "Singapore", "Singapore"),
    ("LHR", "Heathrow Airport", "London", "United Kingdom"),
    ("JFK", "John F Kennedy International Airport", "New York", "USA"),
    ("CDG", "Charles de Gaulle Airport", "Paris", "France"),
    ("HND", "Haneda Airport", "Tokyo", "Japan"),
    ("BKK", "Suvarnabhumi Airport", "Bangkok", "Thailand"),
    ("KUL", "Kuala Lumpur International Airport", "Kuala Lumpur", "Malaysia"),
    ("FRA", "Frankfurt Airport", "Frankfurt", "Germany"),
]


# -------------------------
# AIRLINE DATA
# -------------------------

airlines_data = [
    ("AI", "Air India"),
    ("6E", "IndiGo"),
    ("IX", "Air India Express"),
    ("SG", "SpiceJet"),
    ("QP", "Akasa Air"),
    ("EK", "Emirates"),
    ("QR", "Qatar Airways"),
    ("EY", "Etihad Airways"),
    ("SQ", "Singapore Airlines"),
    ("BA", "British Airways"),
    ("LH", "Lufthansa"),
    ("AF", "Air France"),
    ("KL", "KLM"),
    ("TK", "Turkish Airlines"),
    ("TG", "Thai Airways"),
    ("MH", "Malaysia Airlines"),
    ("JL", "Japan Airlines"),
    ("NH", "All Nippon Airways"),
    ("CX", "Cathay Pacific"),
    ("FZ", "flydubai"),
]


with transaction.atomic():

    airports = {}
    airlines = []
    aircrafts = []

    # -------------------------
    # CREATE AIRPORTS
    # -------------------------

    for code, name, city, country in airports_data:

        airport, created = Airport.objects.get_or_create(
            airport_code=code,
            defaults={
                "airport_name": name,
                "city": city,
                "country": country,
                "is_active": True,
                "is_deleted": False,
            }
        )

        airports[code] = airport


    # -------------------------
    # CREATE AIRLINES
    # -------------------------

    for code, name in airlines_data:

        airline, created = Airline.objects.get_or_create(
            airline_code=code,
            defaults={
                "airline_name": name,
                "is_active": True,
                "is_deleted": False,
            }
        )

        airlines.append(airline)


    # -------------------------
    # CREATE AIRCRAFT
    # -------------------------

    models = [
        "Airbus A320",
        "Airbus A321",
        "Boeing 737-800",
        "Boeing 737 MAX 8",
    ]

    for index, airline in enumerate(airlines):

        aircraft_model = models[index % len(models)]

        aircraft, created = Aircraft.objects.get_or_create(
            registration_number=f"DEMO-{index + 1:03d}",
            defaults={
                "airline": airline,
                "aircraft_name": aircraft_model,
                "total_seats": 180,
                "is_active": True,
                "is_deleted": False,
            }
        )

        aircrafts.append(aircraft)


    # -------------------------
    # FLIGHT ROUTES
    # -------------------------

    routes = [
        ("COK", "DXB", 4, 5500),
        ("COK", "DXB", 4, 6200),
        ("COK", "DXB", 4, 7200),
        ("COK", "DXB", 4, 8500),
        ("COK", "DXB", 4, 9800),

        ("COK", "DEL", 3, 4500),
        ("COK", "BOM", 2, 3900),
        ("COK", "BLR", 1, 2500),
        ("COK", "MAA", 1, 2800),
        ("COK", "HYD", 2, 3500),

        ("TRV", "DXB", 4, 7800),
        ("CCJ", "DOH", 4, 8500),
        ("CNN", "AUH", 4, 9200),
        ("COK", "SIN", 5, 12500),
        ("DEL", "LHR", 10, 35000),

        ("DEL", "JFK", 16, 56000),
        ("BOM", "CDG", 10, 38000),
        ("DEL", "HND", 8, 42000),
        ("COK", "BKK", 4, 11000),
        ("BLR", "KUL", 5, 13500),
    ]


    # -------------------------
    # CREATE FLIGHTS AND FARES
    # -------------------------

    start = (
        timezone.localtime()
        .replace(hour=8, minute=0, second=0, microsecond=0)
        + timedelta(days=2)
    )

    new_flights = 0
    new_fares = 0

    for index, route in enumerate(routes):

        source, destination, hours, price = route

        aircraft = aircrafts[index % len(aircrafts)]

        departure = start + timedelta(
            hours=index % 8
        )

        arrival = departure + timedelta(
            hours=hours
        )

        # Skip inactive aircraft, airlines and airports

        if (
            not aircraft.is_active
            or aircraft.is_deleted
            or not aircraft.airline.is_active
            or aircraft.airline.is_deleted
            or not airports[source].is_active
            or airports[source].is_deleted
            or not airports[destination].is_active
            or airports[destination].is_deleted
        ):
            continue

        # Prevent duplicate scheduled flights

        if Flight.objects.filter(
            aircraft=aircraft,
            departure_airport=airports[source],
            arrival_airport=airports[destination],
            departure_time=departure
        ).exists():
            continue

        # Generate a unique flight number

        number = 9100 + index

        flight_number = (
            f"{aircraft.airline.airline_code}{number}"
        )

        while Flight.objects.filter(
            flight_number=flight_number
        ).exists():

            number += 1

            flight_number = (
                f"{aircraft.airline.airline_code}{number}"
            )

        # Calculate aircraft seat capacity

        total_seats = aircraft.total_seats

        first_capacity = total_seats * 20 // 100

        business_capacity = total_seats * 30 // 100

        economy_capacity = (
            total_seats
            - first_capacity
            - business_capacity
        )

        if min(
            first_capacity,
            business_capacity,
            economy_capacity
        ) <= 0:
            continue

        flight = Flight.objects.create(
            flight_number=flight_number,
            aircraft=aircraft,
            departure_airport=airports[source],
            arrival_airport=airports[destination],
            departure_time=departure,
            arrival_time=arrival,
            description=f"Flight from {source} to {destination}",
            status="scheduled",
            is_active=True,
            is_deleted=False,
        )

        fares = [
            ("economy", price, 500, economy_capacity),
            ("business", price * 2, 1000, business_capacity),
            ("first", price * 3, 1500, first_capacity),
        ]

        for travel_class, amount, discount, capacity in fares:

            FlightFare.objects.create(
                flight=flight,
                travel_class=travel_class,
                price=Decimal(amount),
                discount=Decimal(discount),
                capacity=capacity,
                reserved=0,
                is_active=True,
            )

            new_fares += 1

        new_flights += 1

        print(f"Created: {flight_number} | {source} -> {destination}")


print("Flights created successfully!")
print("New flights:", new_flights)
print("New fares:", new_fares)
print("Total flights:", Flight.objects.count())
print("Total fares:", FlightFare.objects.count())
print("Departure date:", start.date())