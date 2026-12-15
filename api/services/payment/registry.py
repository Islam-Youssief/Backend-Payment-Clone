import dataclasses

import api.core.exceptions as exceptions
import api.services.payment.checkout as checkout
import api.services.payment.fawry as fawry
import api.services.payment.mezza as mezza
import api.services.payment.paymob as paymob
import api.services.payment.paypal as paypal
import api.services.payment.stripe as stripe
import api.services.payment.validators as validators


class _NoValidation:
    def validate(self, data):
        return True


@dataclasses.dataclass(frozen=True)
class VendorEntry:
    client_class: type
    method_name: str
    validator: object = dataclasses.field(default_factory=_NoValidation)


# Only PayPal needs a validator here; the other clients validate inside their own method.
_VENDORS = {
    'paypal': VendorEntry(paypal.PayPalClient, 'pay_with_visa', validators.UserPaymentDataValidator()),
    'stripe': VendorEntry(stripe.StripeClient, 'create_payment_intent'),
    'fawry': VendorEntry(fawry.FawryClient, 'pay_with_visa'),
    'checkout': VendorEntry(checkout.CheckoutClient, 'pay_with_card'),
    'meeza': VendorEntry(mezza.MezzaClient, 'create_payment'),
    'paymob': VendorEntry(paymob.PaymobClient, 'create_payment'),
}


def get_vendor(name):
    if name not in _VENDORS:
        raise exceptions.UnknownVendorError(name)
    return _VENDORS[name]


def vendor_names():
    return list(_VENDORS)
