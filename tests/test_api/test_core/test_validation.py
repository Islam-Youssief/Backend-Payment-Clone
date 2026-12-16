import unittest

from assertpy import assert_that

import api.core.exceptions as exceptions
import api.core.validation as validators


class TestPaymentRequestValidator(unittest.TestCase):

    def setUp(self):
        self.validator = validators.PaymentRequestValidator()
        self.data = {
            "provider": "paypal",
            "currency": "USD",
            "cardHolder": "TESTER TESTING VALUE",
            "cardNumber": "4242424242424242",
            "amount": 100,
            "cvv": "123"
        }

    def test_validate_valid_data_not_raising_error_if_values_are_valid(self):
        result = self.validator.validate(self.data)
        assert_that(result).is_true()

    def test_provider_is_missing(self):
        self.when_removing('provider')
        self.expect_error_raised_with(exceptions.RequiredInputError, "Input <provider> is required", 'provider')

    def test_currency_is_missing(self):
        self.when_removing('currency')
        self.expect_error_raised_with(exceptions.RequiredInputError, "Input <currency> is required", 'currency')

    def test_card_holder_is_missing(self):
        self.when_removing('cardHolder')
        self.expect_error_raised_with(exceptions.RequiredInputError, "Input <cardHolder> is required", 'cardHolder')

    def test_card_number_is_missing(self):
        self.when_removing('cardNumber')
        self.expect_error_raised_with(exceptions.RequiredInputError, "Input <cardNumber> is required", 'cardNumber')

    def test_amount_is_missing(self):
        self.when_removing('amount')
        self.expect_error_raised_with(exceptions.RequiredInputError, "Input <amount> is required", 'amount')

    def test_cvv_is_missing(self):
        self.when_removing('cvv')
        self.expect_error_raised_with(exceptions.RequiredInputError, "Input <cvv> is required", 'cvv')

    def test_validating_having_only_two_names(self):
        self.when_changed('cardHolder', 'Missing Name')
        self.expect_error_raised_with(exceptions.InvalidInputError, "Card holder must contain at least 3 names", 'cardHolder')

    def test_validating_valid_card_number(self):
        self.when_changed('cardNumber', '12345')
        self.expect_error_raised_with(exceptions.InvalidInputError, "Card number must be 16 digits long",'cardNumber')

    def test_validating_having_only_numbers_for_amount(self):
        self.when_changed('amount', '1AAA')
        self.expect_error_raised_with(exceptions.InvalidInputError, "Amount must be valid number", 'amount')
    
    def test_validating_positive_value_for_amount(self):
        self.when_changed('amount', -100)
        self.expect_error_raised_with(exceptions.InvalidInputError, "Amount must be valid number", 'amount')

    def test_validating_valid_cvv_numbers(self):
        self.when_changed('cvv', 'AAAAA')
        self.expect_error_raised_with(exceptions.InvalidInputError, "CVV must be 3 or 4 digits long", 'cvv')
    
    def test_validating_cvv_is_not_less_than_three_numbers(self):
        self.when_changed('cvv', '56')
        self.expect_error_raised_with(exceptions.InvalidInputError, "CVV must be 3 or 4 digits long", 'cvv')

    def test_validating_cvv_is_not_more_than_four_numbers(self):
        self.when_changed('cvv', '12345')
        self.expect_error_raised_with(exceptions.InvalidInputError, "CVV must be 3 or 4 digits long", 'cvv')

    def test_malformed_currency_is_invalid(self):
        for currency in ('usd', 'US', 'USDD', '', 'U$D', 840):
            with self.subTest(currency=currency):
                self.when_changed('currency', currency)
                self.expect_error_raised_with(exceptions.InvalidInputError, "Currency must be 3 uppercase letters", 'currency')

    def test_unknown_provider_is_not_checked_here(self):
        self.when_changed('provider', 'venmo')
        assert_that(self.validator.validate(self.data)).is_true()

    def test_four_digit_cvv_is_valid(self):
        self.when_changed('cvv', '1234')
        assert_that(self.validator.validate(self.data)).is_true()

    def test_float_amount_is_valid(self):
        self.when_changed('amount', 50.75)
        assert_that(self.validator.validate(self.data)).is_true()

    def test_wrongly_typed_values_are_invalid(self):
        cases = {'amount': (True, '50', None), 'cardNumber': (1234567812345678,), 'cvv': (123,), 'cardHolder': (None,)}
        for field, values in cases.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    with self.assertRaises(exceptions.InvalidInputError) as exc:
                        self.validator.validate({**self.data, field: value})
                    assert_that(exc.exception.name).is_equal_to(field)

    def test_trailing_newline_is_not_accepted(self):
        self.when_changed('cvv', '123\n')
        self.expect_error_raised_with(exceptions.InvalidInputError, "CVV must be 3 or 4 digits long", 'cvv')

    def when_removing(self, key):
        del self.data[key]
        return self
    
    def when_changed(self, key, value):
        self.data[key] = value
        return self

    def expect_error_raised_with(self, error, message, name):
        with self.assertRaises(error) as exc:
            self.validator.validate(self.data)
        assert_that(exc.exception.message).is_equal_to(message)
        assert_that(exc.exception.name).is_equal_to(name)


if __name__ == '__main__':
    unittest.main()
