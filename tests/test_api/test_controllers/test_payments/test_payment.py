import http
import unittest

import requests
from assertpy import assert_that

import api.controllers.payments.payment as payment
import api.core.exceptions as exceptions
import api.payment_providers.registry as registry


class TestPaymentController(unittest.TestCase):
    def setUp(self):
        self.json = {'provider': 'paymob', 'amount': 100, 'currency': 'EGP'}
        self.path = '/api/payments'
        self.env = 'lcl'
        self.validator = ValidatorDouble()
        ClientDouble.created_with = None
        ClientDouble.received_payload = None
        ClientDouble.error = None
        self.entry = registry.ProviderEntry(ClientDouble, 'create_payment', to_payload_double, True, frozenset({'EGP'}))
        self.registry = RegistryDouble(self.entry)

    def _controller(self):
        return payment.PaymentController(self, self, self.registry, lambda *args: self.validator.configured_with(*args), lambda: 'ref-1')

    def test_pay_validates_maps_and_calls_the_provider(self):
        response, status_code = self._controller().pay()

        assert_that(status_code).is_equal_to(http.HTTPStatus.CREATED)
        assert_that(response).is_equal_to({
            'url': self.path, 'provider': 'paymob', 'reference': 'ref-1', 'result': {'status': 'ok'}
        })
        assert_that(self.validator.data).is_equal_to(self.json)
        assert_that(self.validator.requires_card).is_true()
        assert_that(self.validator.supported_currencies).is_equal_to(frozenset({'EGP'}))
        assert_that(ClientDouble.created_with).is_equal_to('lcl')
        assert_that(ClientDouble.received_payload).is_equal_to({'mapped': self.json, 'reference': 'ref-1'})

    def test_default_collaborators_are_real(self):
        controller = payment.PaymentController(self, self)
        assert_that(controller._registry).is_equal_to(registry)
        assert_that(controller._reference_factory()).is_instance_of(str)

    def test_missing_provider_returns_bad_request(self):
        del self.json['provider']

        response, status_code = self._controller().pay()

        assert_that(status_code).is_equal_to(http.HTTPStatus.BAD_REQUEST)
        assert_that(response.get('message')).is_equal_to('Input <provider> is required')

    def test_non_object_body_returns_bad_request(self):
        self.json = ['paymob']

        _, status_code = self._controller().pay()

        assert_that(status_code).is_equal_to(http.HTTPStatus.BAD_REQUEST)

    def test_unknown_provider_returns_not_found(self):
        self.registry.error = exceptions.UnknownProviderError('venmo')

        response, status_code = self._controller().pay()

        assert_that(status_code).is_equal_to(http.HTTPStatus.NOT_FOUND)
        assert_that(response.get('message')).is_equal_to('Unknown payment provider <venmo>')

    def test_invalid_input_returns_bad_request_before_calling_the_provider(self):
        self.validator.error = exceptions.InvalidInputError('amount', -1)

        _, status_code = self._controller().pay()

        assert_that(status_code).is_equal_to(http.HTTPStatus.BAD_REQUEST)
        assert_that(ClientDouble.received_payload).is_none()

    def test_provider_response_error_returns_bad_gateway(self):
        ClientDouble.error = exceptions.ResponseError(FailedResponseDouble())

        _, status_code = self._controller().pay()

        assert_that(status_code).is_equal_to(http.HTTPStatus.BAD_GATEWAY)

    def test_unreachable_provider_returns_bad_gateway(self):
        ClientDouble.error = requests.ConnectionError('refused')

        response, status_code = self._controller().pay()

        assert_that(status_code).is_equal_to(http.HTTPStatus.BAD_GATEWAY)
        assert_that(response.get('message')).is_equal_to('Payment provider <paymob> is unavailable')


class TestProviderListController(unittest.TestCase):
    def test_returns_registered_provider_names(self):
        class RegistryNamesDouble:
            def provider_names(self):
                return ['paymob', 'stripe']

        response, status_code = payment.ProviderListController(RegistryNamesDouble()).list_providers()

        assert_that(status_code).is_equal_to(http.HTTPStatus.OK)
        assert_that(response).is_equal_to({'providers': ['paymob', 'stripe']})


def to_payload_double(data, reference):
    return {'mapped': data, 'reference': reference}


class RegistryDouble:
    def __init__(self, entry):
        self._entry = entry
        self.error = None

    def get_provider(self, name):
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


class ClientDouble:
    created_with = None
    received_payload = None
    error = None

    def __init__(self, env):
        ClientDouble.created_with = env

    def create_payment(self, payload):
        if ClientDouble.error:
            raise ClientDouble.error
        ClientDouble.received_payload = payload
        return self

    def json(self):
        return {'status': 'ok'}


class FailedResponseDouble:
    status_code = 500
    text = 'boom'

    def json(self):
        return {'error': 'boom'}
