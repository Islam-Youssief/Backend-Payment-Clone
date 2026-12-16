import re

import api.core.exceptions as exceptions


CUSTOMER_NAME_MAX_LENGTH = 120


class PaymentRequestValidator:
    REQUIRED_FIELDS = ('amount', 'currency')
    REQUIRED_CARD_FIELDS = ('holder', 'number', 'cvv', 'expiryMonth', 'expiryYear')

    def __init__(self, requires_card: bool = False, supported_currencies: frozenset[str] | None = None):
        self._requires_card = requires_card
        self._supported_currencies = supported_currencies

    def validate(self, data):
        self._validate_required_fields(data, self.REQUIRED_FIELDS)
        self._validate_amount(data['amount'])
        self._validate_currency(data['currency'])
        self._validate_customer_name(data)
        if self._requires_card:
            self._validate_card(data)
        return True

    def _validate_card(self, data):
        if 'card' not in data:
            raise exceptions.RequiredInputError('card')
        card = data['card']
        if not isinstance(card, dict):
            raise exceptions.InvalidInputError(pname='card', invalid_value=card, message='Card must be an object')
        self._validate_required_fields(card, self.REQUIRED_CARD_FIELDS, prefix='card.')
        self._validate_having_many_names(card['holder'])
        self._validate_card_number(card['number'])
        self._validate_cvv(card['cvv'])
        self._validate_expiry_month(card['expiryMonth'])
        self._validate_expiry_year(card['expiryYear'])

    def _validate_required_fields(self, data, fields, prefix: str = ''):
        for required_field in fields:
            if required_field not in data:
                raise exceptions.RequiredInputError(f'{prefix}{required_field}')

    def _validate_currency(self, currency):
        if not isinstance(currency, str) or not re.fullmatch(r'[A-Z]{3}', currency):
            raise exceptions.InvalidInputError(pname='currency', invalid_value=currency, message='Currency must be 3 uppercase letters')
        if self._supported_currencies is not None and currency not in self._supported_currencies:
            message = f'Currency must be one of {sorted(self._supported_currencies)} for this provider'
            raise exceptions.InvalidInputError(pname='currency', invalid_value=currency, message=message)

    def _validate_customer_name(self, data):
        name = data.get('customerName')
        if 'customerName' in data and (not isinstance(name, str) or not name.strip()):
            raise exceptions.InvalidInputError(pname='customerName', invalid_value=name, message='Customer name must be a non-empty string')
        elif 'customerName' in data and len(name) > CUSTOMER_NAME_MAX_LENGTH:
            message = f'Customer name must be at most {CUSTOMER_NAME_MAX_LENGTH} characters'
            raise exceptions.InvalidInputError(pname='customerName', invalid_value=name, message=message)

    def _validate_having_many_names(self, card_holder):
        if not isinstance(card_holder, str) or len(card_holder.split()) < 3:
            raise exceptions.InvalidInputError(pname='card.holder', invalid_value=card_holder, message='Card holder must contain at least 3 names')

    def _validate_card_number(self, card):
        if not isinstance(card, str) or not re.fullmatch(r'[0-9]{16}', card):
            raise exceptions.InvalidInputError(pname='card.number', invalid_value=card, message='Card number must be 16 digits long')

    def _validate_amount(self, amount):
        is_number = isinstance(amount, (int, float)) and not isinstance(amount, bool)
        if not is_number or amount <= 0:
            raise exceptions.InvalidInputError(pname='amount', invalid_value=amount, message='Amount must be valid number')

    def _validate_cvv(self, cvv):
        if not isinstance(cvv, str) or not re.fullmatch(r'[0-9]{3,4}', cvv):
            raise exceptions.InvalidInputError(pname='card.cvv', invalid_value=cvv, message='CVV must be 3 or 4 digits long')

    def _validate_expiry_month(self, month):
        if not self._is_integer(month) or not 1 <= month <= 12:
            raise exceptions.InvalidInputError(pname='card.expiryMonth', invalid_value=month, message='Expiry month must be between 1 and 12')

    def _validate_expiry_year(self, year):
        if not self._is_integer(year) or not 1000 <= year <= 9999:
            raise exceptions.InvalidInputError(pname='card.expiryYear', invalid_value=year, message='Expiry year must be 4 digits long')

    def _is_integer(self, value) -> bool:
        return isinstance(value, int) and not isinstance(value, bool)
