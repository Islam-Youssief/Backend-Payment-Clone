import unittest

import requests
from assertpy import assert_that

import api.core.exceptions as exceptions
import api.payment_providers.registry as registry
import api.repositories.payment_repository as payment_repository
import api.services.payment_service as payment_service


class TestPaymentService(unittest.TestCase):
    def setUp(self):
        self.env = 'lcl'
        self.events = []
        self.validator = ValidatorDouble()
        self.repository = RepositoryDouble(self.events)
        ClientDouble.events = self.events
        ClientDouble.created_with = None
        ClientDouble.received_payload = None
        ClientDouble.error = None
        ClientDouble.json_error = None
        entry = registry.ProviderEntry(ClientDouble, 'create_payment', to_payload_double, True, frozenset({'EGP'}))
        self.registry = RegistryDouble(entry)
        self.service = payment_service.PaymentService(
            self, self.registry, lambda *args: self.validator.configured_with(*args), lambda: 'ref-1', self.repository
        )

    def test_pay_validates_maps_and_calls_the_provider(self):
        body = self._get_dummy_body()

        result = self.service.pay(body)

        assert_that(result).is_equal_to(payment_service.PaymentResult('paymob', 'ref-1', {'status': 'ok'}))
        assert_that(self.registry.requested_provider).is_equal_to('paymob')
        assert_that(self.validator.data).is_equal_to(body)
        assert_that(self.validator.requires_card).is_true()
        assert_that(self.validator.supported_currencies).is_equal_to(frozenset({'EGP'}))
        assert_that(ClientDouble.created_with).is_equal_to('lcl')
        assert_that(ClientDouble.received_payload).is_equal_to({'mapped': body, 'reference': 'ref-1'})

    def test_the_payment_is_recorded_as_pending_before_calling_the_provider_then_accepted(self):
        self.service.pay(self._get_dummy_body())

        assert_that(self.events).is_equal_to(['added:pending', 'provider_called', 'status:ref-1:accepted'])

    def test_the_recorded_payment_holds_only_the_business_fields(self):
        body = {**self._get_dummy_body(), 'amount': 19.99, 'customerName': 'Jane Doe'}

        self.service.pay(body)

        payment = self.repository.added[0]
        assert_that((payment.id, payment.provider, payment.amount_minor, payment.currency, payment.customer_name)).is_equal_to(
            ('ref-1', 'paymob', 1999, 'EGP', 'Jane Doe')
        )

    def test_default_collaborators_are_real(self):
        service = payment_service.PaymentService(self)
        assert_that(service._registry).is_equal_to(registry)
        assert_that(service._reference_factory()).is_instance_of(str)
        assert_that(service._repository).is_instance_of(payment_repository.PaymentRepository)

    def test_missing_provider_raises_required_input_error(self):
        body = self._get_dummy_body()
        del body['provider']
        with self.assertRaises(exceptions.RequiredInputError) as exc:
            self.service.pay(body)
        assert_that(exc.exception.name).is_equal_to('provider')
        assert_that(self.events).is_empty()

    def test_non_object_body_raises_invalid_input_error(self):
        with self.assertRaises(exceptions.InvalidInputError) as exc:
            self.service.pay(['paymob'])
        assert_that(exc.exception.name).is_equal_to('body')

    def test_unknown_provider_is_raised(self):
        self.registry.error = exceptions.UnknownProviderError('venmo')
        with self.assertRaises(exceptions.UnknownProviderError):
            self.service.pay(self._get_dummy_body())

    def test_invalid_input_is_raised_before_calling_the_provider(self):
        self.validator.error = exceptions.InvalidInputError('amount', -1)
        with self.assertRaises(exceptions.InvalidInputError):
            self.service.pay(self._get_dummy_body())
        assert_that(ClientDouble.received_payload).is_none()
        assert_that(self.events).is_empty()

    def test_provider_response_error_is_raised_and_the_payment_is_marked_failed(self):
        ClientDouble.error = exceptions.ResponseError(FailedResponseDouble())
        with self.assertRaises(exceptions.ResponseError):
            self.service.pay(self._get_dummy_body())
        assert_that(self.events).is_equal_to(['added:pending', 'provider_called', 'status:ref-1:failed'])

    def test_unreachable_provider_is_raised_as_provider_unavailable_with_its_cause(self):
        ClientDouble.error = requests.ConnectionError('refused')
        with self.assertRaises(exceptions.ProviderUnavailableError) as exc:
            self.service.pay(self._get_dummy_body())
        assert_that(exc.exception.provider).is_equal_to('paymob')
        assert_that(exc.exception.__cause__).is_same_as(ClientDouble.error)
        assert_that(self.events).is_equal_to(['added:pending', 'provider_called', 'status:ref-1:failed'])

    def test_unreadable_provider_response_is_raised_as_unavailable_and_the_payment_is_marked_failed(self):
        ClientDouble.json_error = requests.exceptions.JSONDecodeError('Expecting value', 'Request was not matched', 0)
        with self.assertRaises(exceptions.ProviderUnavailableError) as exc:
            self.service.pay(self._get_dummy_body())
        assert_that(exc.exception.__cause__).is_same_as(ClientDouble.json_error)
        assert_that(self.events).is_equal_to(['added:pending', 'provider_called', 'status:ref-1:failed'])

    def _get_dummy_body(self):
        return {'provider': 'paymob', 'amount': 100, 'currency': 'EGP'}


class TestPaymentServiceSummary(unittest.TestCase):

    def test_summary_totals_per_currency_and_per_provider(self):
        repository = TotalsRepositoryDouble([
            payment_repository.ProviderCurrencyTotal('fawry', 'EGP', 10050, 1),
            payment_repository.ProviderCurrencyTotal('paymob', 'EGP', 2500, 2),
            payment_repository.ProviderCurrencyTotal('paypal', 'EUR', 100, 1),
            payment_repository.ProviderCurrencyTotal('paypal', 'USD', 1999, 1),
        ])

        summary = payment_service.PaymentService(None, repository=repository).summary()

        assert_that(summary).is_equal_to(payment_service.PaymentsSummary(
            transactions=5,
            totals=[
                payment_service.CurrencyTotal('EGP', 12550, 3),
                payment_service.CurrencyTotal('EUR', 100, 1),
                payment_service.CurrencyTotal('USD', 1999, 1),
            ],
            providers=[
                payment_service.ProviderSummary('fawry', [payment_service.CurrencyTotal('EGP', 10050, 1)]),
                payment_service.ProviderSummary('paymob', [payment_service.CurrencyTotal('EGP', 2500, 2)]),
                payment_service.ProviderSummary('paypal', [
                    payment_service.CurrencyTotal('EUR', 100, 1),
                    payment_service.CurrencyTotal('USD', 1999, 1),
                ]),
            ],
        ))

    def test_summary_is_empty_without_accepted_payments(self):
        summary = payment_service.PaymentService(None, repository=TotalsRepositoryDouble([])).summary()

        assert_that(summary).is_equal_to(payment_service.PaymentsSummary(0, [], []))


class TotalsRepositoryDouble:
    def __init__(self, totals):
        self._totals = totals

    def accepted_totals(self):
        return self._totals


def to_payload_double(data, reference):
    return {'mapped': data, 'reference': reference}


class RegistryDouble:
    def __init__(self, entry):
        self._entry = entry
        self.error = None
        self.requested_provider = None

    def get_provider(self, name):
        self.requested_provider = name
        if self.error:
            raise self.error
        return self._entry


class ValidatorDouble:
    def __init__(self):
        self.data = None
        self.error = None
        self.requires_card = None
        self.supported_currencies = None

    def configured_with(self, requires_card, supported_currencies):
        self.requires_card = requires_card
        self.supported_currencies = supported_currencies
        return self

    def validate(self, data):
        self.data = data
        if self.error:
            raise self.error


class RepositoryDouble:
    def __init__(self, events):
        self.events = events
        self.added = []

    def add(self, payment):
        self.added.append(payment)
        self.events.append(f'added:{payment.status}')

    def set_status(self, reference, status):
        self.events.append(f'status:{reference}:{status}')


class ClientDouble:
    events = None
    created_with = None
    received_payload = None
    error = None
    json_error = None

    def __init__(self, env):
        ClientDouble.created_with = env

    def create_payment(self, payload):
        ClientDouble.events.append('provider_called')
        if ClientDouble.error:
            raise ClientDouble.error
        ClientDouble.received_payload = payload
        return self

    def json(self):
        if ClientDouble.json_error:
            raise ClientDouble.json_error
        return {'status': 'ok'}


class FailedResponseDouble:
    status_code = 500
    text = 'boom'

    def json(self):
        return {'error': 'boom'}
