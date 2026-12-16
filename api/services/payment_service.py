import dataclasses
import uuid

import requests

import api.core.exceptions as exceptions
import api.core.validation as validation
import api.payment_providers.registry as payment_registry


@dataclasses.dataclass(frozen=True)
class PaymentResult:
    provider: str
    reference: str
    provider_response: dict


def _new_reference() -> str:
    return str(uuid.uuid4())


class PaymentService:
    def __init__(self, config, registry=None, validator_factory=None, reference_factory=None):
        self._config = config
        self._registry = registry or payment_registry
        self._validator_factory = validator_factory or validation.PaymentRequestValidator
        self._reference_factory = reference_factory or _new_reference

    def pay(self, body) -> PaymentResult:
        provider = self._provider_name(body)
        entry = self._registry.get_provider(provider)
        self._validator_factory(entry.requires_card, entry.supported_currencies).validate(body)
        reference = self._reference_factory()
        response = self._call_provider(provider, entry, entry.to_payload(body, reference))
        return PaymentResult(provider, reference, response.json())

    def _provider_name(self, body):
        if not isinstance(body, dict):
            raise exceptions.InvalidInputError(pname='body', invalid_value=body, message='Request body must be a JSON object')
        if 'provider' not in body:
            raise exceptions.RequiredInputError('provider')
        return body['provider']

    def _call_provider(self, provider, entry, payload):
        client = entry.client_class(self._config.env)
        try:
            return getattr(client, entry.method_name)(payload)
        except requests.RequestException as exc:
            raise exceptions.ProviderUnavailableError(provider) from exc
