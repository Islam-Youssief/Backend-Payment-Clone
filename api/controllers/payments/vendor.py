import http
import logging

import api.controllers.base as base
import api.core.exceptions as exceptions
import api.payment_providers.registry as payment_registry


class VendorPaymentController:
    def __init__(self, flask_request, config, vendor, registry=None):
        self._flask_request = flask_request
        self._config = config
        self._vendor = vendor
        self._registry = registry or payment_registry

    @property
    def _body(self):
        return self._flask_request.json

    def pay(self):
        try:
            entry = self._registry.get_provider(self._vendor)
            entry.validator.validate(self._body)
            client = entry.client_class(self._config.env)
            response = getattr(client, entry.method_name)(self._body)
            return self._serialize(response), http.HTTPStatus.CREATED
        except exceptions.UnknownProviderError as exc:
            return self._as_error_response(exc, http.HTTPStatus.NOT_FOUND)
        except (exceptions.RequiredInputError, exceptions.InvalidInputError) as exc:
            return self._as_error_response(exc, http.HTTPStatus.BAD_REQUEST)
        except exceptions.ResponseError as exc:
            return self._as_error_response(exc, http.HTTPStatus.BAD_GATEWAY)

    def _serialize(self, response):
        return {'url': self._flask_request.path, 'vendor': self._vendor, 'result': response.json()}

    def _as_error_response(self, error, status):
        logging.error(f'Creating error response: {error} {status}')
        return base.CoreErrorSerializer(error, status).serialize(self._flask_request.path), status


class ProviderListController:
    def __init__(self, registry=None):
        self._registry = registry or payment_registry

    def list_providers(self):
        return {'providers': self._registry.provider_names()}, http.HTTPStatus.OK
