import http
import logging

import api.controllers.base as base
import api.core.exceptions as exceptions
import api.payment_providers.registry as payment_registry
import api.services.payment_service as payment_service


class PaymentController:
    def __init__(self, flask_request, config, service=None):
        self._flask_request = flask_request
        self._service = service or payment_service.PaymentService(config)

    @property
    def _body(self):
        return self._flask_request.json

    def pay(self):
        try:
            result = self._service.pay(self._body)
            return self._serialize(result), http.HTTPStatus.CREATED
        except exceptions.UnknownProviderError as exc:
            return self._as_error_response(exc, http.HTTPStatus.NOT_FOUND)
        except (exceptions.RequiredInputError, exceptions.InvalidInputError) as exc:
            return self._as_error_response(exc, http.HTTPStatus.BAD_REQUEST)
        except (exceptions.ResponseError, exceptions.ProviderUnavailableError) as exc:
            return self._as_error_response(exc, http.HTTPStatus.BAD_GATEWAY)

    def _serialize(self, result):
        return {
            'url': self._flask_request.path,
            'provider': result.provider,
            'reference': result.reference,
            'result': result.provider_response,
        }

    def _as_error_response(self, error, status):
        logging.error(f'Creating error response: {error} {status}')
        return base.CoreErrorSerializer(error, status).serialize(self._flask_request.path), status


class ProviderListController:
    def __init__(self, registry=None):
        self._registry = registry or payment_registry

    def list_providers(self):
        return {'providers': self._registry.provider_names()}, http.HTTPStatus.OK
