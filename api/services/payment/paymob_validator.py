import api.core.exceptions as exceptions

REQUIRED_FIELDS = ["amount", "currency", "payment_methods"]
PAYMOB_CURRENCY = "EGP"


class PaymobPaymentDataValidator:
    def validate(self, data):
        self._validate_required_fields(data)
        self._validate_amount_is_integer(data["amount"])
        self._validate_amount(data["amount"])
        self._validate_currency(data["currency"])
        self._validate_payment_methods(data["payment_methods"])

    def _validate_required_fields(self, data):
        for field in REQUIRED_FIELDS:
            if field not in data:
                raise exceptions.RequiredInputError(field)

    def _validate_amount(self, amount):
        if amount <= 0:
            raise exceptions.InvalidInputError("amount", amount)

    def _validate_amount_is_integer(self, amount):
        if not isinstance(amount, int) or isinstance(amount, bool):
            raise exceptions.InvalidInputError("amount", amount)

    def _validate_currency(self, currency):
        if currency != PAYMOB_CURRENCY:
            raise exceptions.InvalidInputError("currency", currency)

    def _validate_payment_methods(self, payment_methods):
        if not isinstance(payment_methods, list) or not payment_methods:
            raise exceptions.InvalidInputError("payment_methods", payment_methods)
