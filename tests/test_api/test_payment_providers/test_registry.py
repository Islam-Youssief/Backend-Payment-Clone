import pytest

import api.core.exceptions as exceptions
import api.payment_providers.registry as registry


@pytest.mark.parametrize('name', ['paypal', 'stripe', 'fawry', 'checkout', 'meeza', 'paymob'])
def test_every_vendor_method_exists_on_its_client(name):
    entry = registry.get_vendor(name)

    assert callable(getattr(entry.client_class, entry.method_name))


def test_vendor_names_lists_all_vendors():
    assert set(registry.vendor_names()) == {'paypal', 'stripe', 'fawry', 'checkout', 'meeza', 'paymob'}


def test_unknown_vendor_raises():
    with pytest.raises(exceptions.UnknownVendorError) as error:
        registry.get_vendor('venmo')

    assert error.value.vendor == 'venmo'


def test_vendor_without_validator_accepts_any_data():
    assert registry.get_vendor('stripe').validator.validate({}) is True
