from django.core.management.base import BaseCommand
from django.utils import timezone

from bookings.models import Booking
from bookings.services import release_pending


class Command(BaseCommand):

    help = 'Expire pending bookings and release reserved seats.'

    def handle(self, *args, **options):

        booking_ids = list(
            Booking.objects.filter(
                status=Booking.Status.PENDING,
                expires_at__lte=timezone.now()
            ).values_list('id', flat=True)
        )

        expired_count = 0

        for booking_id in booking_ids:

            booking = release_pending(
                booking_id=booking_id,
                expired=True
            )

            if booking.status == Booking.Status.EXPIRED:
                expired_count += 1

        self.stdout.write(
            f'Expired bookings: {expired_count}'
        )