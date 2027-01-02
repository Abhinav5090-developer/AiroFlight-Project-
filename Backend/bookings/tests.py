from django.test import SimpleTestCase
from .serializers import BookingCreateSerializer

class BookingInputTests(SimpleTestCase):

    def test_valid_input(self):

        serializer = BookingCreateSerializer(
            data={
                "cart_item": 1,
                "passenger_ids": [1, 2],
                "seat_numbers": ["11A", "11B"],
            }
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors
        )

    def test_duplicate_passengers_rejected(self):

        serializer = BookingCreateSerializer(
            data={
                "cart_item": 1,
                "passenger_ids": [1, 1],
                "seat_numbers": ["11A", "11B"],
            }
        )

        self.assertFalse(serializer.is_valid())