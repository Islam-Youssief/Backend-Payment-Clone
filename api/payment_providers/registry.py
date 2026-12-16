import dataclasses

import api.core.exceptions as exceptions
import api.payment_providers.checkout as checkout
import api.payment_providers.fawry as fawry
import api.payment_providers.mezza as mezza
import api.payment_providers.paymob as paymob
import api.payment_providers.paypal as paypal
import api.payment_providers.stripe as stripe
import api.core.validation as validators


class _NoValidation:
    def validate(self, data):
        return True


@dataclasses.dataclass(frozen=True)
class ProviderEntry:
    client_class: type
    method_name: str
    validator: object = dataclasses.field(default_factory=_NoValidation)


# Only PayPal needs a validator here; the other clients validate inside their own method.
_PROVIDERS = {
    'paypal': ProviderEntry(paypal.PayPalClient, 'pay_with_visa', validators.PaymentRequestValidator(requires_card=True)),
    'stripe': ProviderEntry(stripe.StripeClient, 'create_payment_intent'),
    'fawry': ProviderEntry(fawry.FawryClient, 'pay_with_visa'),
    'checkout': ProviderEntry(checkout.CheckoutClient, 'pay_with_card'),
    'meeza': ProviderEntry(mezza.MezzaClient, 'create_payment'),
    'paymob': ProviderEntry(paymob.PaymobClient, 'create_payment'),
}


def get_provider(name):
    if name not in _PROVIDERS:
        raise exceptions.UnknownProviderError(name)
    return _PROVIDERS[name]


def provider_names():
    return list(_PROVIDERS)
