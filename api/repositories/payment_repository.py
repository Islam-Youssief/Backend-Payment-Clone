import dataclasses

import sqlalchemy as sa

import api.models as models


@dataclasses.dataclass(frozen=True)
class ProviderCurrencyTotal:
    provider: str
    currency: str
    amount_minor: int
    transactions: int


class PaymentRepository:
    def __init__(self, session=None):
        self._session = session or models.db.session

    def add(self, payment) -> None:
        self._session.add(payment)
        self._session.commit()

    def set_status(self, reference: str, status: str) -> None:
        self._session.get(models.Payment, reference).status = status
        self._session.commit()

    def accepted_totals(self) -> list[ProviderCurrencyTotal]:
        query = (
            sa.select(
                models.Payment.provider,
                models.Payment.currency,
                sa.func.sum(models.Payment.amount_minor),
                sa.func.count(),
            )
            .where(models.Payment.status == models.PaymentStatus.ACCEPTED)
            .group_by(models.Payment.provider, models.Payment.currency)
            .order_by(models.Payment.provider, models.Payment.currency)
        )
        return [ProviderCurrencyTotal(*row) for row in self._session.execute(query)]
