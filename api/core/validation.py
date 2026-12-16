import re

import api.core.exceptions as exceptions


class PaymentRequestValidator:
    REQUIRED_FIELDS = ('provider', 'amount', 'currency', 'cardHolder', 'cardNumber', 'cvv')

    def validate(self, data):
        self._validate_required_fileds(data)
        self._validate_currency(data.get('currency'))
        self._validate_having_many_names(data.get('cardHolder'))
        self._validate_card_number(data.get('cardNumber'))
        self._validate_amount(data.get('amount'))
        self._validate_cvv(data.get('cvv'))
        return True

    def _validate_required_fileds(self, data):
        for required_field in self.REQUIRED_FIELDS:
            if required_field not in data:
                raise exceptions.RequiredInputError(required_field)

    def _validate_currency(self, currency):
        if not isinstance(currency, str) or not re.fullmatch(r'[A-Z]{3}', currency):
            raise exceptions.InvalidInputError(pname='currency', invalid_value=currency, message='Currency must be 3 uppercase letters')

    def _validate_having_many_names(self, card_holder):
        if not isinstance(card_holder, str) or len(card_holder.split()) < 3:
            raise exceptions.InvalidInputError(pname='cardHolder', invalid_value=card_holder, message='Card holder must contain at least 3 names')

    def _validate_card_number(self, card):
        if not isinstance(card, str) or not re.fullmatch(r'[0-9]{16}', card):
            raise exceptions.InvalidInputError(pname='cardNumber', invalid_value=card, message='Card number must be 16 digits long')

    def _validate_amount(self, amount):
        is_number = isinstance(amount, (int, float)) and not isinstance(amount, bool)
        if not is_number or amount <= 0:
            raise exceptions.InvalidInputError(pname='amount', invalid_value=amount, message='Amount must be valid number')
    
    def _validate_cvv(self, cvv):
        if not isinstance(cvv, str) or not re.fullmatch(r'[0-9]{3,4}', cvv):
            raise exceptions.InvalidInputError(pname='cvv', invalid_value=cvv, message='CVV must be 3 or 4 digits long')
