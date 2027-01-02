"""Process queued booking confirmation emails."""

import os
import time

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections

from bookings.models import BookingEmailNotification
from bookings.notifications import process_booking_email


class Command(BaseCommand):

    help = "Send queued booking confirmation emails."

    def add_arguments(self, parser):

        parser.add_argument(
            "--watch",
            action="store_true"
        )

        parser.add_argument(
            "--interval",
            type=int,
            default=5
        )

        parser.add_argument(
            "--limit",
            type=int,
            default=20
        )

        parser.add_argument(
            "--booking-id",
            type=int
        )

    def handle(self, *args, **options):

        if not settings.AIRO_ENABLE_BOOKING_EMAILS:
            raise CommandError(
                "Booking emails are disabled."
            )

        if not (
            os.environ.get("BREVO_API_KEY")
            and os.environ.get("BREVO_SENDER_EMAIL")
        ):
            raise CommandError(
                "Brevo email credentials are missing."
            )

        if options["interval"] < 1 or options["limit"] < 1:
            raise CommandError(
                "Interval and limit must be positive."
            )

        self.stdout.write("Booking email worker started.")

        try:

            while True:

                close_old_connections()

                notifications = (
                    BookingEmailNotification.objects.filter(
                        state=BookingEmailNotification.State.QUEUED
                    ).order_by("created_at", "pk")
                )

                if options["booking_id"]:
                    notifications = notifications.filter(
                        booking_id=options["booking_id"]
                    )

                notification_ids = list(
                    notifications.values_list(
                        "pk", flat=True
                    )[:options["limit"]]
                )

                for notification_id in notification_ids:

                    notification = process_booking_email(
                        notification_id
                    )

                    if notification is not None:

                        self.stdout.write(
                            f"Notification {notification.pk}: "
                            f"{notification.state}"
                        )

                if not options["watch"]:
                    break

                time.sleep(options["interval"])

        except KeyboardInterrupt:

            self.stdout.write("Booking email worker stopped.")