import dataclasses
from typing import Callable

import api.core.exceptions as exceptions
import api.payment_providers.checkout as checkout
import api.payment_providers.fawry as fawry
import api.payment_providers.mezza as mezza
import api.payment_providers.paymob as paymob
import api.payment_providers.paypal as paypal
import api.payment_providers.stripe as stripe

EGP_ONLY = frozenset({'EGP'})


@dataclasses.dataclass(frozen=True)
class ProviderEntry:
    client_class: type
    method_name: str
    to_payload: Callable
    requires_card: bool
    supported_currencies: frozenset[str] | None = None


_PROVIDERS = {
    'paypal': ProviderEntry(paypal.PayPalClient, 'pay_with_visa', paypal.to_payload, requires_card=True),
    'stripe': ProviderEntry(stripe.StripeClient, 'create_payment_intent', stripe.to_payload, requires_card=True),
    'fawry': ProviderEntry(fawry.FawryClient, 'pay_with_visa', fawry.to_payload, requires_card=True, supported_currencies=EGP_ONLY),
    'checkout': ProviderEntry(checkout.CheckoutClient, 'pay_with_card', checkout.to_payload, requires_card=True),
    'meeza': ProviderEntry(mezza.MezzaClient, 'create_payment', mezza.to_payload, requires_card=False, supported_currencies=EGP_ONLY),
    'paymob': ProviderEntry(paymob.PaymobClient, 'create_payment', paymob.to_payload, requires_card=False, supported_currencies=EGP_ONLY),
}


def get_provider(name):
    if name not in _PROVIDERS:
        raise exceptions.UnknownProviderError(name)
    return _PROVIDERS[name]


def all_providers() -> dict[str, ProviderEntry]:
    return dict(_PROVIDERS)
