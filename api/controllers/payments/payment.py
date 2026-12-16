import http
import logging

import api.controllers.base as base
import api.core.exceptions as exceptions
import api.core.money as money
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
        providers = [self._serialize(name, entry) for name, entry in self._registry.all_providers().items()]
        return {'providers': providers}, http.HTTPStatus.OK

    def _serialize(self, name, entry):
        currencies = sorted(entry.supported_currencies) if entry.supported_currencies is not None else None
        return {'name': name, 'requiresCard': entry.requires_card, 'supportedCurrencies': currencies}


class PaymentSummaryController:
    def __init__(self, config, service=None):
        self._service = service or payment_service.PaymentService(config)

    def summary(self):
        summary = self._service.summary()
        return {
            'transactions': summary.transactions,
            'totals': self._serialize_totals(summary.totals),
            'providers': [
                {'provider': provider.provider, 'totals': self._serialize_totals(provider.totals)}
                for provider in summary.providers
            ],
        }, http.HTTPStatus.OK

    def _serialize_totals(self, totals):
        return [
            {'currency': total.currency, 'amount': money.to_major_units(total.amount_minor), 'transactions': total.transactions}
            for total in totals
        ]
