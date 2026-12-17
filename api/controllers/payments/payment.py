import http
import logging
import uuid

import requests

import api.controllers.base as base
import api.core.exceptions as exceptions
import api.core.validation as validation
import api.payment_providers.registry as payment_registry


def _new_reference() -> str:
    return str(uuid.uuid4())


class PaymentController:
    def __init__(self, flask_request, config, registry=None, validator_factory=None, reference_factory=None):
        self._flask_request = flask_request
        self._config = config
        self._registry = registry or payment_registry
        self._validator_factory = validator_factory or validation.PaymentRequestValidator
        self._reference_factory = reference_factory or _new_reference

    @property
    def _body(self):
        return self._flask_request.json

    def pay(self):
        try:
            provider = self._provider_name()
            entry = self._registry.get_provider(provider)
            self._validator_factory(entry.requires_card, entry.supported_currencies).validate(self._body)
            reference = self._reference_factory()
            response = self._call_provider(provider, entry, entry.to_payload(self._body, reference))
            return self._serialize(provider, reference, response), http.HTTPStatus.CREATED
        except exceptions.UnknownProviderError as exc:
            return self._as_error_response(exc, http.HTTPStatus.NOT_FOUND)
        except (exceptions.RequiredInputError, exceptions.InvalidInputError) as exc:
            return self._as_error_response(exc, http.HTTPStatus.BAD_REQUEST)
        except (exceptions.ResponseError, exceptions.ProviderUnavailableError) as exc:
            return self._as_error_response(exc, http.HTTPStatus.BAD_GATEWAY)

    def _provider_name(self):
        if not isinstance(self._body, dict):
            raise exceptions.InvalidInputError(pname='body', invalid_value=self._body, message='Request body must be a JSON object')
        if 'provider' not in self._body:
            raise exceptions.RequiredInputError('provider')
        return self._body['provider']

    def _call_provider(self, provider, entry, payload):
        client = entry.client_class(self._config.env)
        try:
            return getattr(client, entry.method_name)(payload)
        except requests.RequestException as exc:
            raise exceptions.ProviderUnavailableError(provider) from exc

    def _serialize(self, provider, reference, response):
        return {'url': self._flask_request.path, 'provider': provider, 'reference': reference, 'result': response.json()}

    def _as_error_response(self, error, status):
        logging.error(f'Creating error response: {error} {status}')
        return base.CoreErrorSerializer(error, status).serialize(self._flask_request.path), status


class ProviderListController:
    def __init__(self, registry=None):
        self._registry = registry or payment_registry

    def list_providers(self):
        return {'providers': self._registry.provider_names()}, http.HTTPStatus.OK
