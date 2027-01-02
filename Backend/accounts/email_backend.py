import os
import requests

from django.core.mail.backends.base import BaseEmailBackend


class BrevoEmailBackend(BaseEmailBackend):

    def send_messages(self, email_messages):

        sent_count = 0

        for message in email_messages:

            try:
                if (
                    message.attachments
                    or message.cc
                    or message.bcc
                    or message.reply_to
                    or getattr(message, "alternatives", [])
                    or message.content_subtype != "plain"
                    or len(message.to) != 1
                ):
                    raise ValueError(
                        "This backend supports single-recipient text emails only."
                    )

                payload = {
                    "sender": {
                        "name": "AiroFlight",
                        "email": os.environ["BREVO_SENDER_EMAIL"]
                    },
                    "to": [
                        {"email": message.to[0]}
                    ],
                    "subject": message.subject,
                    "textContent": message.body
                }

                response = requests.post(
                    "https://api.brevo.com/v3/smtp/email",
                    headers={
                        "accept":"application/json",
                        "api-key": os.environ["BREVO_API_KEY"],
                        "Content-Type": "application/json"
                    },
                    json=payload,
                    timeout=15,
                    allow_redirects=False
                )

                if response.status_code != 201:
                    raise RuntimeError(
                        f"Brevo email failed: HTTP {response.status_code}"
                    )

                sent_count += 1

            except (
                requests.RequestException,
                RuntimeError,
                ValueError,
                KeyError
            ):
                if not self.fail_silently:
                    raise

        return sent_count
    