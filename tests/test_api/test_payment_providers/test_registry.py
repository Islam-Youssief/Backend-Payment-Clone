import pytest

import api.core.exceptions as exceptions
import api.payment_providers.registry as registry


@pytest.mark.parametrize('name', ['paypal', 'stripe', 'fawry', 'checkout', 'meeza', 'paymob'])
def test_every_provider_method_exists_on_its_client(name):
    entry = registry.get_provider(name)

    assert callable(getattr(entry.client_class, entry.method_name))


def test_provider_names_lists_all_providers():
    assert set(registry.provider_names()) == {'paypal', 'stripe', 'fawry', 'checkout', 'meeza', 'paymob'}


def test_unknown_provider_raises():
    with pytest.raises(exceptions.UnknownProviderError) as error:
        registry.get_provider('venmo')

    assert error.value.provider == 'venmo'


def test_vendor_without_validator_accepts_any_data():
    assert registry.get_provider('stripe').validator.validate({}) is True
