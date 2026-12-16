import unittest

from assertpy import assert_that

import api.app as app_factory
import api.models as models
import api.repositories.payment_repository as payment_repository


class TestPaymentRepository(unittest.TestCase):
    def setUp(self):
        self.app = app_factory.create_app('INFO', InMemoryConfig())
        self.context = self.app.app_context()
        self.context.push()
        models.db.create_all()
        self.repository = payment_repository.PaymentRepository()

    def tearDown(self):
        models.db.session.remove()
        models.db.drop_all()
        self.context.pop()

    def test_default_session_is_the_database_session(self):
        assert_that(self.repository._session).is_equal_to(models.db.session)

    def test_add_persists_the_payment(self):
        self.repository.add(self._get_dummy_payment('ref-1'))

        saved = models.db.session.get(models.Payment, 'ref-1')
        assert_that(saved.provider).is_equal_to('paymob')
        assert_that(saved.amount_minor).is_equal_to(2000)
        assert_that(saved.currency).is_equal_to('EGP')
        assert_that(saved.status).is_equal_to(models.PaymentStatus.ACCEPTED)
        assert_that(saved.created_at).is_not_none()

    def test_set_status_updates_the_stored_payment(self):
        self.repository.add(self._get_dummy_payment('ref-1', status=models.PaymentStatus.PENDING))

        self.repository.set_status('ref-1', models.PaymentStatus.ACCEPTED)

        assert_that(models.db.session.get(models.Payment, 'ref-1').status).is_equal_to(models.PaymentStatus.ACCEPTED)

    def test_accepted_totals_group_by_provider_and_currency(self):
        self.repository.add(self._get_dummy_payment('ref-1', provider='paymob', amount_minor=2000))
        self.repository.add(self._get_dummy_payment('ref-2', provider='paymob', amount_minor=500))
        self.repository.add(self._get_dummy_payment('ref-3', provider='paypal', currency='USD', amount_minor=1999))
        self.repository.add(self._get_dummy_payment('ref-4', provider='paypal', currency='EUR', amount_minor=100))

        totals = self.repository.accepted_totals()

        assert_that(totals).is_equal_to([
            payment_repository.ProviderCurrencyTotal('paymob', 'EGP', 2500, 2),
            payment_repository.ProviderCurrencyTotal('paypal', 'EUR', 100, 1),
            payment_repository.ProviderCurrencyTotal('paypal', 'USD', 1999, 1),
        ])

    def test_failed_payments_are_not_counted(self):
        self.repository.add(self._get_dummy_payment('ref-1', status=models.PaymentStatus.FAILED))

        assert_that(self.repository.accepted_totals()).is_empty()

    def test_totals_are_empty_without_payments(self):
        assert_that(self.repository.accepted_totals()).is_empty()

    def _get_dummy_payment(self, reference, provider='paymob', currency='EGP', amount_minor=2000, status=models.PaymentStatus.ACCEPTED):
        return models.Payment(
            id=reference, provider=provider, amount_minor=amount_minor, currency=currency, status=status
        )


class InMemoryConfig:
    database_url = 'sqlite://'
