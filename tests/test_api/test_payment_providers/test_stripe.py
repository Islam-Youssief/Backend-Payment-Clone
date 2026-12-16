import unittest
import os

from assertpy import assert_that

import api.services.requests_service as requests_service
import api.payment_providers.stripe as stripe
import tests.doubles.requests as requests_doubles

class TestStripePayload(unittest.TestCase):

    def test_maps_unified_request_to_flat_stripe_payment_intent(self):
        data = {
            "provider": "stripe",
            "amount": 19.99,
            "currency": "USD",
            "card": {"holder": "Ahmed Mohamed Ali", "number": "4242424242424242", "cvv": "123", "expiryMonth": 3, "expiryYear": 2030},
        }
        payload = stripe.to_payload(data, 'ref-1')
        assert_that(payload).is_equal_to({
            'amount': 1999,
            'currency': 'usd',
            'confirm': 'true',
            'payment_method_data[type]': 'card',
            'payment_method_data[card][number]': '4242424242424242',
            'payment_method_data[card][exp_month]': 3,
            'payment_method_data[card][exp_year]': 2030,
            'payment_method_data[card][cvc]': '123',
            'payment_method_data[billing_details][name]': 'Ahmed Mohamed Ali',
            'metadata[reference]': 'ref-1',
        })


class TestStripeClient(unittest.TestCase):

    def setUp(self):
        os.environ['STRIPE_SECRET_KEY'] = 'fake_secret_key'
        self.request_sender = requests_doubles.RequestSenderDouble(json={'id': 'pi_fake_123'})
        self.client = stripe.StripeClient('lcl',self.request_sender)

    def test_client_uses_real_if_doubles_are_not_sent(self):
        client_without_doubles = stripe.StripeClient("lcl")
        assert_that(client_without_doubles._request_sender).is_instance_of(requests_service.WiremockRequester)

    def test_create_payment_intents_calls_stripe_correctly(self):
        data = {
            "provider": "stripe",
            "amount": 100,
            "currency": "USD",
            "card": {
                "holder": "TESTER TESTING PAYMENT",
                "number": "4242424242424242",
                "cvv": "123",
                "expiryMonth": 12,
                "expiryYear": 2030
            }
        }
        response = self.client.create_payment_intent(data=data)
        assert_that(response.json().get('id')).is_equal_to('pi_fake_123')

        self.request_sender.assert_that_request_is_called_with(
              method="POST",
              url=stripe.STRIPE_PAYMENT_INTENTS_URL,
              data=data,
              headers={
                   "Authorization":"Bearer fake_secret_key"
              }
         )
          
if __name__ == '__main__':
    unittest.main()
