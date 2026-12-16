import hashlib

import api.core.config as configurations
import api.services.requests_service as requests_service

FAWRY_PAYMENT_URL = 'atfawry.com/ECommerceWeb/Fawry/payments/charge'
FAWRY_YEAR_MODULO = 100


def to_payload(data, reference):
    card = data['card']
    return {
        'merchantRefNum': reference,
        'amount': data['amount'],
        'cardNumber': card['number'],
        'cardExpiryYear': f"{card['expiryYear'] % FAWRY_YEAR_MODULO:02d}",
        'cardExpiryMonth': f"{card['expiryMonth']:02d}",
        'cvv': card['cvv'],
    }


class FawryClient:
    def __init__(self, env, test_request_sender=None, test_signature_builder=None):
        self._env = env
        self._request_sender = test_request_sender or requests_service.get_service(self._env)
        self._signature_builder = test_signature_builder or _FawrySignatureBuilder()

    def pay_with_visa(self, data):
        """
        Executes a card payment using Fawry's server-to-server API.
        The data dictionary should at least contain:
        - merchantRefNum: Unique order identifier
        - customerProfileId: (Optional) Customer ID
        - amount: Order total amount
        - cardNumber: Credit card number
        - cardExpiryYear: 2-digit expiry year
        - cardExpiryMonth: 2-digit expiry month
        - cvv: 3-digit CVV
        """
        data['signature'] = self._signature_builder.build_signature(data)
        response = self._request_sender.request(
            method='POST', 
            url=FAWRY_PAYMENT_URL, 
            json=data, 
            headers={'Content-Type': 'application/json'}
        )
        return response


class _FawrySignatureBuilder:
    def __init__(self):
        self._secure_key = configurations.PaymentsConfig.fawry_security_key
        self._merchant_code = configurations.PaymentsConfig.fawry_merchant_code

    def build_signature(self, data):
        """
        Generates the SHA-256 signature required by Fawry Card Payment API.
        Format: merchantCode + merchantRefNum + customerProfileId + paymentMethod + amount + cardNumber + cardExpiryYear + cardExpiryMonth + cvv + secureKey
        """
        merchant_ref_num = data.get('merchantRefNum', '')
        customer_profile_id = data.get('customerProfileId', '')
        payment_method = data.get('paymentMethod', 'CARD')
        amount = f"{float(data.get('amount', 0)):.2f}"
        card_number = data.get('cardNumber', '')
        expiry_year = data.get('cardExpiryYear', '')
        expiry_month = data.get('cardExpiryMonth', '')
        cvv = data.get('cvv', '')
        signature_string = (
            f"{self._merchant_code}{merchant_ref_num}{customer_profile_id}"
            f"{payment_method}{amount}{card_number}{expiry_year}"
            f"{expiry_month}{cvv}{self._secure_key}"
        )
        return hashlib.sha256(signature_string.encode('utf-8')).hexdigest()