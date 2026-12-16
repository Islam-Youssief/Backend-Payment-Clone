import pytest

import api.core.exceptions as exceptions
import api.payment_providers.registry as registry

PROVIDERS = ['paypal', 'stripe', 'fawry', 'checkout', 'meeza', 'paymob']


@pytest.mark.parametrize('name', PROVIDERS)
def test_every_provider_method_exists_on_its_client(name):
    entry = registry.get_provider(name)

    assert callable(getattr(entry.client_class, entry.method_name))


@pytest.mark.parametrize('name', PROVIDERS)
def test_every_provider_has_a_payload_mapper(name):
    assert callable(registry.get_provider(name).to_payload)


def test_all_providers_lists_every_provider_in_order():
    assert list(registry.all_providers()) == PROVIDERS


def test_unknown_provider_raises():
    with pytest.raises(exceptions.UnknownProviderError) as error:
        registry.get_provider('venmo')

    assert error.value.provider == 'venmo'


@pytest.mark.parametrize('name', ['paypal', 'stripe', 'fawry', 'checkout'])
def test_card_providers_require_a_card(name):
    assert registry.get_provider(name).requires_card is True


@pytest.mark.parametrize('name', ['meeza', 'paymob'])
def test_redirect_providers_do_not_require_a_card(name):
    assert registry.get_provider(name).requires_card is False


@pytest.mark.parametrize('name', ['fawry', 'meeza', 'paymob'])
def test_egyptian_providers_only_support_egp(name):
    assert registry.get_provider(name).supported_currencies == frozenset({'EGP'})


@pytest.mark.parametrize('name', ['paypal', 'stripe', 'checkout'])
def test_international_providers_accept_any_currency(name):
    assert registry.get_provider(name).supported_currencies is None
