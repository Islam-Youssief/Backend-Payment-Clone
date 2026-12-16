import dataclasses
import uuid

import requests

import api.core.exceptions as exceptions
import api.core.money as money
import api.core.validation as validation
import api.models as models
import api.payment_providers.registry as payment_registry
import api.repositories.payment_repository as payment_repository


@dataclasses.dataclass(frozen=True)
class PaymentResult:
    provider: str
    reference: str
    provider_response: dict


@dataclasses.dataclass(frozen=True)
class CurrencyTotal:
    currency: str
    amount_minor: int
    transactions: int


@dataclasses.dataclass(frozen=True)
class ProviderSummary:
    provider: str
    totals: list[CurrencyTotal]


@dataclasses.dataclass(frozen=True)
class PaymentsSummary:
    transactions: int
    totals: list[CurrencyTotal]
    providers: list[ProviderSummary]


def _new_reference() -> str:
    return str(uuid.uuid4())


class PaymentService:
    def __init__(self, config, registry=None, validator_factory=None, reference_factory=None, repository=None):
        self._config = config
        self._registry = registry or payment_registry
        self._validator_factory = validator_factory or validation.PaymentRequestValidator
        self._reference_factory = reference_factory or _new_reference
        self._repository = repository or payment_repository.PaymentRepository()

    def pay(self, body) -> PaymentResult:
        provider = self._provider_name(body)
        entry = self._registry.get_provider(provider)
        self._validator_factory(entry.requires_card, entry.supported_currencies).validate(body)
        reference = self._reference_factory()
        payload = entry.to_payload(body, reference)
        self._repository.add(self._new_pending_payment(body, provider, reference))
        try:
            provider_response = self._call_provider(provider, entry, payload)
        except (exceptions.ResponseError, exceptions.ProviderUnavailableError):
            self._repository.set_status(reference, models.PaymentStatus.FAILED)
            raise
        self._repository.set_status(reference, models.PaymentStatus.ACCEPTED)
        return PaymentResult(provider, reference, provider_response)

    def _new_pending_payment(self, body, provider, reference):
        return models.Payment(
            id=reference,
            provider=provider,
            amount_minor=money.to_minor_units(body['amount']),
            currency=body['currency'],
            customer_name=body.get('customerName'),
            status=models.PaymentStatus.PENDING,
        )

    def _provider_name(self, body):
        if not isinstance(body, dict):
            raise exceptions.InvalidInputError(pname='body', invalid_value=body, message='Request body must be a JSON object')
        if 'provider' not in body:
            raise exceptions.RequiredInputError('provider')
        return body['provider']

    def _call_provider(self, provider, entry, payload) -> dict:
        client = entry.client_class(self._config.env)
        try:
            return getattr(client, entry.method_name)(payload).json()
        except requests.RequestException as exc:
            raise exceptions.ProviderUnavailableError(provider) from exc

    def summary(self) -> PaymentsSummary:
        rows = self._repository.accepted_totals()
        return PaymentsSummary(
            transactions=sum(row.transactions for row in rows),
            totals=self._totals_per_currency(rows),
            providers=[
                ProviderSummary(provider, self._totals_per_currency([row for row in rows if row.provider == provider]))
                for provider in dict.fromkeys(row.provider for row in rows)
            ],
        )

    def _totals_per_currency(self, rows) -> list[CurrencyTotal]:
        amounts = {}
        transactions = {}
        for row in rows:
            amounts[row.currency] = amounts.get(row.currency, 0) + row.amount_minor
            transactions[row.currency] = transactions.get(row.currency, 0) + row.transactions
        return [CurrencyTotal(currency, amounts[currency], transactions[currency]) for currency in sorted(amounts)]
