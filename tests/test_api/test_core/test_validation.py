import unittest

from assertpy import assert_that

import api.core.exceptions as exceptions
import api.core.validation as validators


class ValidatorAssertions:
    def when_removing(self, key):
        del self.data[key]

    def when_changed(self, key, value):
        self.data[key] = value

    def expect_error_raised_with(self, error, message, name, data=None):
        with self.assertRaises(error) as exc:
            self.validator.validate(self.data if data is None else data)
        assert_that(exc.exception.message).is_equal_to(message)
        assert_that(exc.exception.name).is_equal_to(name)


class TestPaymentRequestValidator(ValidatorAssertions, unittest.TestCase):

    def setUp(self):
        self.validator = validators.PaymentRequestValidator()
        self.data = {"amount": 100, "currency": "EGP"}

    def test_valid_data_without_card_is_accepted(self):
        assert_that(self.validator.validate(self.data)).is_true()

    def test_card_is_not_validated_when_not_required(self):
        self.when_changed('card', 'not a card')
        assert_that(self.validator.validate(self.data)).is_true()

    def test_each_core_field_is_required(self):
        for field in ('amount', 'currency'):
            with self.subTest(field=field):
                data = {key: value for key, value in self.data.items() if key != field}
                with self.assertRaises(exceptions.RequiredInputError) as exc:
                    self.validator.validate(data)
                assert_that(exc.exception.message).is_equal_to(f"Input <{field}> is required")

    def test_provider_is_not_validated_here(self):
        self.when_changed('provider', 'venmo')
        assert_that(self.validator.validate(self.data)).is_true()

    def test_currency_outside_the_supported_set_is_invalid(self):
        validator = validators.PaymentRequestValidator(supported_currencies=frozenset({'EGP'}))
        self.when_changed('currency', 'USD')
        with self.assertRaises(exceptions.InvalidInputError) as exc:
            validator.validate(self.data)
        assert_that(exc.exception.message).is_equal_to("Currency must be one of ['EGP'] for this provider")
        assert_that(exc.exception.name).is_equal_to('currency')

    def test_currency_inside_the_supported_set_is_valid(self):
        validator = validators.PaymentRequestValidator(supported_currencies=frozenset({'EGP'}))
        assert_that(validator.validate(self.data)).is_true()

    def test_customer_name_is_optional(self):
        assert_that(self.validator.validate({**self.data, 'customerName': 'Jane Doe'})).is_true()

    def test_too_long_customer_name_is_invalid(self):
        self.when_changed('customerName', 'a' * 121)
        self.expect_error_raised_with(exceptions.InvalidInputError, "Customer name must be at most 120 characters", 'customerName')

    def test_blank_or_non_string_customer_name_is_invalid(self):
        for name in ('', '   ', None, 5):
            with self.subTest(name=name):
                self.when_changed('customerName', name)
                self.expect_error_raised_with(exceptions.InvalidInputError, "Customer name must be a non-empty string", 'customerName')

    def test_float_amount_is_valid(self):
        self.when_changed('amount', 50.75)
        assert_that(self.validator.validate(self.data)).is_true()

    def test_invalid_amount(self):
        for amount in (0, -100, '1AAA', '50', True, None):
            with self.subTest(amount=amount):
                self.when_changed('amount', amount)
                self.expect_error_raised_with(exceptions.InvalidInputError, "Amount must be valid number", 'amount')

    def test_malformed_currency_is_invalid(self):
        for currency in ('usd', 'US', 'USDD', '', 'U$D', 840):
            with self.subTest(currency=currency):
                self.when_changed('currency', currency)
                self.expect_error_raised_with(exceptions.InvalidInputError, "Currency must be 3 uppercase letters", 'currency')


class TestPaymentRequestValidatorWithCard(ValidatorAssertions, unittest.TestCase):

    def setUp(self):
        self.validator = validators.PaymentRequestValidator(requires_card=True)
        self.data = {
            "amount": 100,
            "currency": "USD",
            "card": {
                "holder": "TESTER TESTING VALUE",
                "number": "4242424242424242",
                "cvv": "123",
                "expiryMonth": 12,
                "expiryYear": 2030,
            },
        }

    def test_valid_data_with_card_is_accepted(self):
        assert_that(self.validator.validate(self.data)).is_true()

    def test_card_is_missing(self):
        self.when_removing('card')
        self.expect_error_raised_with(exceptions.RequiredInputError, "Input <card> is required", 'card')

    def test_card_must_be_an_object(self):
        self.when_changed('card', '4242424242424242')
        self.expect_error_raised_with(exceptions.InvalidInputError, "Card must be an object", 'card')

    def test_each_card_field_is_required(self):
        for field in ('holder', 'number', 'cvv', 'expiryMonth', 'expiryYear'):
            with self.subTest(field=field):
                card = {key: value for key, value in self.data['card'].items() if key != field}
                self.expect_error_raised_with(
                    exceptions.RequiredInputError, f"Input <card.{field}> is required", f'card.{field}', {**self.data, 'card': card}
                )

    def test_core_fields_are_still_validated(self):
        self.when_changed('currency', 'usd')
        self.expect_error_raised_with(exceptions.InvalidInputError, "Currency must be 3 uppercase letters", 'currency')

    def test_holder_with_fewer_than_three_names_is_invalid(self):
        for holder in ('Missing Name', '', None):
            with self.subTest(holder=holder):
                self.when_card_field('holder', holder)
                self.expect_error_raised_with(exceptions.InvalidInputError, "Card holder must contain at least 3 names", 'card.holder')

    def test_malformed_card_number_is_invalid(self):
        for number in ('12345', '1234567812345678\n', '1234abcd12345678', 4242424242424242):
            with self.subTest(number=number):
                self.when_card_field('number', number)
                self.expect_error_raised_with(exceptions.InvalidInputError, "Card number must be 16 digits long", 'card.number')

    def test_malformed_cvv_is_invalid(self):
        for cvv in ('56', '12345', 'AAAAA', '123\n', 123):
            with self.subTest(cvv=cvv):
                self.when_card_field('cvv', cvv)
                self.expect_error_raised_with(exceptions.InvalidInputError, "CVV must be 3 or 4 digits long", 'card.cvv')

    def test_four_digit_cvv_is_valid(self):
        self.when_card_field('cvv', '1234')
        assert_that(self.validator.validate(self.data)).is_true()

    def test_invalid_expiry_month(self):
        for month in (0, 13, '12', True, None):
            with self.subTest(month=month):
                self.when_card_field('expiryMonth', month)
                self.expect_error_raised_with(exceptions.InvalidInputError, "Expiry month must be between 1 and 12", 'card.expiryMonth')

    def test_invalid_expiry_year(self):
        for year in (30, 20300, '2030', False, None):
            with self.subTest(year=year):
                self.when_card_field('expiryYear', year)
                self.expect_error_raised_with(exceptions.InvalidInputError, "Expiry year must be 4 digits long", 'card.expiryYear')

    def when_card_field(self, key, value):
        self.data['card'][key] = value


if __name__ == '__main__':
    unittest.main()
