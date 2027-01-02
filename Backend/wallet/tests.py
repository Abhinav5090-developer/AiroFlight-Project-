from decimal import Decimal
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from rest_framework.exceptions import NotFound, ValidationError

from .models import Wallet, WalletTransaction
from .services import recharge


@override_settings(DEBUG=True, AIRO_ENABLE_DEMO_WALLET=True)
class WalletTests(TestCase):

    def setUp(self):

        self.user = get_user_model().objects.create_user(
            username="wallet_test_user",
            password="test-only-password"
        )

    def test_recharge_is_idempotent(self):

        key = uuid4()

        recharge(self.user, Decimal("100.00"), key)
        recharge(self.user, Decimal("100.00"), key)

        self.assertEqual(
            Wallet.objects.get(user=self.user).balance,
            Decimal("100.00")
        )

        self.assertEqual(
            WalletTransaction.objects.count(),
            1
        )

    def test_recharge_rejects_different_amount_same_id(self):

        key = uuid4()

        recharge(self.user, Decimal("100.00"), key)

        with self.assertRaises(ValidationError):

            recharge(self.user, Decimal("200.00"), key)

    def test_demo_disabled(self):

        with override_settings(AIRO_ENABLE_DEMO_WALLET=False):

            with self.assertRaises(NotFound):

                recharge(
                    self.user,
                    Decimal("100.00"),
                    uuid4()
                )