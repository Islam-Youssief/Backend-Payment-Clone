import api.core.config as configurations
import api.core.money as money
import api.services.requests_service as requests_service
import api.core.validation as validators


STRIPE_PAYMENT_INTENTS_URL = "https://api.stripe.com/v1/payments_intents"


def to_payload(data, reference):
    card = data['card']
    return {
        'amount': money.to_minor_units(data['amount']),
        'currency': data['currency'].lower(),
        'confirm': 'true',
        'payment_method_data[type]': 'card',
        'payment_method_data[card][number]': card['number'],
        'payment_method_data[card][exp_month]': card['expiryMonth'],
        'payment_method_data[card][exp_year]': card['expiryYear'],
        'payment_method_data[card][cvc]': card['cvv'],
        'payment_method_data[billing_details][name]': card['holder'],
        'metadata[reference]': reference,
    }


class StripeClient:
    def __init__(self,env,test_request_sender=None):
        self._env = env
        self._request_sender = test_request_sender or requests_service.get_service(self._env)
        self._validator = validators.PaymentRequestValidator(requires_card=True)

    @property
    def _headers(self):
         return {
            "Authorization": f"Bearer {configurations.PaymentsConfig().stripe_secret_key}"
        }

    def create_payment_intent(self,data):
        self._validator.validate(data)
        response = self._request_sender.request(
             method="POST",
             url=STRIPE_PAYMENT_INTENTS_URL,
             data=data,
             headers=self._headers
        )
        return response

