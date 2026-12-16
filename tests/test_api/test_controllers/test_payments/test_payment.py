import http
import unittest

from assertpy import assert_that

import api.controllers.payments.payment as payment
import api.core.exceptions as exceptions
import api.payment_providers.registry as registry
import api.services.payment_service as payment_service


class TestPaymentController(unittest.TestCase):
    def setUp(self):
        self.json = {'provider': 'paymob', 'amount': 100, 'currency': 'EGP'}
        self.path = '/api/payments'
        self.service = ServiceDouble()
        self.controller = payment.PaymentController(self, None, self.service)

    def test_pay_returns_the_serialized_result_with_created(self):
        response, status_code = self.controller.pay()

        assert_that(status_code).is_equal_to(http.HTTPStatus.CREATED)
        assert_that(response).is_equal_to({
            'url': self.path, 'provider': 'paymob', 'reference': 'ref-1', 'result': {'status': 'ok'}
        })
        assert_that(self.service.received_body).is_equal_to(self.json)

    def test_default_service_is_real(self):
        controller = payment.PaymentController(self, self)
        assert_that(controller._service).is_instance_of(payment_service.PaymentService)

    def test_unknown_provider_returns_not_found(self):
        self.service.error = exceptions.UnknownProviderError('venmo')

        response, status_code = self.controller.pay()

        assert_that(status_code).is_equal_to(http.HTTPStatus.NOT_FOUND)
        assert_that(response.get('message')).is_equal_to('Unknown payment provider <venmo>')

    def test_required_input_error_returns_bad_request(self):
        self.service.error = exceptions.RequiredInputError('provider')

        response, status_code = self.controller.pay()

        assert_that(status_code).is_equal_to(http.HTTPStatus.BAD_REQUEST)
        assert_that(response.get('message')).is_equal_to('Input <provider> is required')

    def test_invalid_input_error_returns_bad_request(self):
        self.service.error = exceptions.InvalidInputError('amount', -1)

        _, status_code = self.controller.pay()

        assert_that(status_code).is_equal_to(http.HTTPStatus.BAD_REQUEST)

    def test_provider_response_error_returns_bad_gateway(self):
        self.service.error = exceptions.ResponseError(FailedResponseDouble())

        _, status_code = self.controller.pay()

        assert_that(status_code).is_equal_to(http.HTTPStatus.BAD_GATEWAY)

    def test_unavailable_provider_returns_bad_gateway(self):
        self.service.error = exceptions.ProviderUnavailableError('paymob')

        response, status_code = self.controller.pay()

        assert_that(status_code).is_equal_to(http.HTTPStatus.BAD_GATEWAY)
        assert_that(response.get('message')).is_equal_to('Payment provider <paymob> is unavailable')


class TestProviderListController(unittest.TestCase):
    def test_describes_each_registered_provider(self):
        response, status_code = payment.ProviderListController(ProvidersRegistryDouble()).list_providers()

        assert_that(status_code).is_equal_to(http.HTTPStatus.OK)
        assert_that(response).is_equal_to({'providers': [
            {'name': 'paymob', 'requiresCard': False, 'supportedCurrencies': ['EGP', 'USD']},
            {'name': 'stripe', 'requiresCard': True, 'supportedCurrencies': None},
        ]})

    def test_default_registry_is_real(self):
        assert_that(payment.ProviderListController()._registry).is_equal_to(registry)


class TestPaymentSummaryController(unittest.TestCase):

    def test_summary_is_serialized_in_major_units(self):
        service = SummaryServiceDouble(payment_service.PaymentsSummary(
            transactions=3,
            totals=[payment_service.CurrencyTotal('EGP', 12550, 3)],
            providers=[payment_service.ProviderSummary('paymob', [payment_service.CurrencyTotal('EGP', 12550, 3)])],
        ))

        response, status_code = payment.PaymentSummaryController(None, service).summary()

        assert_that(status_code).is_equal_to(http.HTTPStatus.OK)
        assert_that(response).is_equal_to({
            'transactions': 3,
            'totals': [{'currency': 'EGP', 'amount': 125.5, 'transactions': 3}],
            'providers': [{'provider': 'paymob', 'totals': [{'currency': 'EGP', 'amount': 125.5, 'transactions': 3}]}],
        })

    def test_default_service_is_real(self):
        controller = payment.PaymentSummaryController(None)
        assert_that(controller._service).is_instance_of(payment_service.PaymentService)


class ProvidersRegistryDouble:
    def all_providers(self):
        return {
            'paymob': registry.ProviderEntry(None, 'create_payment', None, False, frozenset({'USD', 'EGP'})),
            'stripe': registry.ProviderEntry(None, 'create_payment_intent', None, True),
        }


class SummaryServiceDouble:
    def __init__(self, summary):
        self._summary = summary

    def summary(self):
        return self._summary


class ServiceDouble:
    def __init__(self):
        self.received_body = None
        self.error = None

    def pay(self, body):
        self.received_body = body
        if self.error:
            raise self.error
        return payment_service.PaymentResult('paymob', 'ref-1', {'status': 'ok'})


class FailedResponseDouble:
    status_code = 500
    text = 'boom'

    def json(self):
        return {'error': 'boom'}
