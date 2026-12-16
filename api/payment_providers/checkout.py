import os
import json

import api.core.config as configuration
import api.services.requests_service as requests_service
import api.core.money as money


CHECKOUT_PAYMENT_URL = "api.sandbox.checkout.com/payments"
CHECKOUT_CARD_SOURCE_TYPE = "card"


def to_payload(data, reference):
    card = data['card']
    return {
        'source': {
            'type': CHECKOUT_CARD_SOURCE_TYPE,
            'number': card['number'],
            'cvv': card['cvv'],
            'expiry_month': card['expiryMonth'],
            'expiry_year': card['expiryYear'],
        },
        'currency': data['currency'],
        'amount': money.to_minor_units(data['amount']),
        'processing_channel_id': configuration.PaymentsConfig().checkout_processing_channel_id,
        'reference': reference,
    }


class CheckoutClient:
    def __init__(self, env, test_request_sender=None):
        self._env = env 
        self._request_sender = test_request_sender or requests_service.get_service(env)
        
    
    def pay_with_card(self, data):
        response = self._request_sender.request(method='POST', url=f'{configuration.PaymentsConfig().checkout_prefix_code}.{CHECKOUT_PAYMENT_URL}', json=data, headers=self._headers)
        return response

    @property
    def _headers(self):
        return{
            'Content-Type':'application/json',
            'Authorization': f"Bearer {configuration.PaymentsConfig().checkout_secret_key}"
        }
