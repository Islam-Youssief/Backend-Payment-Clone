import unittest
import os 
from assertpy import assert_that

import api.services.requests_service as requests_service
import api.payment_providers.checkout as checkout

import tests.doubles.requests as requests_doubles

import api.core.config as configuration

class TestCheckoutPayload(unittest.TestCase):

    def test_maps_unified_request_to_checkout_payment(self):
        data = {
            "provider": "checkout",
            "amount": 19.99,
            "currency": "USD",
            "card": {"holder": "Ahmed Mohamed Ali", "number": "4242424242424242", "cvv": "123", "expiryMonth": 3, "expiryYear": 2030},
        }
        payload = checkout.to_payload(data, 'ref-1')
        assert_that(payload).is_equal_to({
            'source': {'type': 'card', 'number': '4242424242424242', 'cvv': '123', 'expiry_month': 3, 'expiry_year': 2030},
            'currency': 'USD',
            'amount': 1999,
            'processing_channel_id': 'pc_test_123',
            'reference': 'ref-1',
        })


class TestCheckoutClient(unittest.TestCase):
    def setUp(self):
        self.request_sender = requests_doubles.RequestSenderDouble(json={'message': 'success'})
        self.client = checkout.CheckoutClient('lcl', self.request_sender)

    def test_client_uses_real_if_doubles_are_not_sent(self):
        client_without_doubles = checkout.CheckoutClient('lcl')
        assert_that(client_without_doubles._request_sender).is_instance_of(requests_service.WiremockRequester)

    
    def test_pay_with_card_calls_requests_with_expected_params(self):
        response = self.client.pay_with_card(data=self._get_dummy_card())
        assert_that(response.json().get('message')).is_equal_to('success')
        self.request_sender.assert_that_request_is_called_with(
            method='POST',
            url=f'{configuration.PaymentsConfig().checkout_prefix_code}.{checkout.CHECKOUT_PAYMENT_URL}',
            json=self._get_dummy_card(),
            headers={
                'Authorization': f"Bearer {configuration.PaymentsConfig().checkout_secret_key}",
                'Content-Type': 'application/json'
            }
        )

    def _get_dummy_card(self):
        return {
            "source": {
                "type": "card",
                "number": "2242424242424242",
                "cvv": "100",
                "expiry_month": 12,
                "expiry_year": 2030
            },
            "currency": "USD",
            "amount": 1000,
            "processing_channel_id": "pc_test_123"
        }
    

