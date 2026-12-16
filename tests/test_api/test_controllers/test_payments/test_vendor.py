import http
import unittest

from assertpy import assert_that

import api.controllers.payments.vendor as vendor
import api.core.exceptions as exceptions
import api.payment_providers.registry as registry


class TestVendorPaymentController(unittest.TestCase):
    def setUp(self):
        self.json = {'amount': 100}
        self.path = '/api/payments/paymob'
        self.env = 'lcl'
        self.validator = ValidatorDouble()
        ClientDouble.created_with = None
        ClientDouble.received_data = None
        self.entry = registry.ProviderEntry(ClientDouble, 'create_payment', self.validator)
        self.registry = RegistryDouble(self.entry)

    def _controller(self, vendor_name='paymob'):
        return vendor.VendorPaymentController(self, self, vendor_name, self.registry)

    def test_pay_validates_then_calls_the_vendor_method(self):
        response, status_code = self._controller().pay()

        assert_that(status_code).is_equal_to(http.HTTPStatus.CREATED)
        assert_that(response).is_equal_to({'url': self.path, 'vendor': 'paymob', 'result': {'status': 'ok'}})
        assert_that(self.validator.data).is_equal_to(self.json)
        assert_that(ClientDouble.created_with).is_equal_to('lcl')
        assert_that(ClientDouble.received_data).is_equal_to(self.json)

    def test_unknown_vendor_returns_not_found(self):
        self.registry.error = exceptions.UnknownProviderError('venmo')

        response, status_code = self._controller('venmo').pay()

        assert_that(status_code).is_equal_to(http.HTTPStatus.NOT_FOUND)
        assert_that(response.get('message')).is_equal_to('Unknown payment provider <venmo>')

    def test_required_input_error_returns_bad_request(self):
        self.validator.error = exceptions.RequiredInputError('amount')

        response, status_code = self._controller().pay()

        assert_that(status_code).is_equal_to(http.HTTPStatus.BAD_REQUEST)
        assert_that(response.get('message')).is_equal_to('Input <amount> is required')

    def test_invalid_input_error_returns_bad_request(self):
        self.validator.error = exceptions.InvalidInputError('amount', -1)

        _, status_code = self._controller().pay()

        assert_that(status_code).is_equal_to(http.HTTPStatus.BAD_REQUEST)

    def test_vendor_response_error_returns_bad_gateway(self):
        ClientDouble.error = exceptions.ResponseError(FailedResponseDouble())

        _, status_code = self._controller().pay()

        ClientDouble.error = None
        assert_that(status_code).is_equal_to(http.HTTPStatus.BAD_GATEWAY)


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

    def validate(self, data):
        self.data = data
        if self.error:
            raise self.error


class ClientDouble:
    created_with = None
    received_data = None
    error = None

    def __init__(self, env):
        ClientDouble.created_with = env

    def create_payment(self, data):
        ClientDouble.received_data = data
        if ClientDouble.error:
            raise ClientDouble.error
        return self

    def json(self):
        return {'status': 'ok'}


class FailedResponseDouble:
    status_code = 500
    text = 'boom'

    def json(self):
        return {'error': 'boom'}


class TestProviderListController(unittest.TestCase):
    def test_returns_registered_provider_names(self):
        class RegistryNamesDouble:
            def provider_names(self):
                return ['paymob', 'stripe']

        response, status_code = vendor.ProviderListController(RegistryNamesDouble()).list_providers()

        assert_that(status_code).is_equal_to(http.HTTPStatus.OK)
        assert_that(response).is_equal_to({'providers': ['paymob', 'stripe']})
