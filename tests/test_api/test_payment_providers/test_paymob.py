import os
import unittest
from unittest.mock import patch

from assertpy import assert_that

import api.core.exceptions as exceptions
import api.payment_providers.paymob as paymob
import api.payment_providers.paymob_validator as paymob_validator
import api.services.requests_service as requests_service
import tests.doubles.requests as requests_doubles


class TestPaymobPayload(unittest.TestCase):

    def test_maps_unified_request_to_paymob_intention(self):
        payload = paymob.to_payload({"provider": "paymob", "amount": 20.5, "currency": "EGP"}, 'ref-1')
        assert_that(payload).is_equal_to({
            "amount": 2050,
            "currency": "EGP",
            "payment_methods": [158],
            "special_reference": "ref-1",
        })

    def test_the_payload_is_accepted_by_the_paymob_validator(self):
        payload = paymob.to_payload({"amount": 2000, "currency": "EGP"}, 'ref-1')
        paymob_validator.PaymobPaymentDataValidator().validate(payload)


class TestPaymobPaymentClient(unittest.TestCase):
    def setUp(self):
        self.request_sender = requests_doubles.RequestSenderDouble(json={"message": "success"})
        self.validator = ValidatorDouble()
        self.headers_builder = HeadersBuilderDouble()
        self.client = paymob.PaymobClient("lcl", self.request_sender, self.validator, self.headers_builder)

    def test_client_uses_real_collaborators_if_doubles_are_not_sent(self):
        client = paymob.PaymobClient("prd")
        assert_that(client._request_sender).is_instance_of(requests_service.RequestsWrapper)
        assert_that(client._validator).is_instance_of(paymob_validator.PaymobPaymentDataValidator)
        assert_that(client._headers_builder).is_instance_of(paymob._PaymobAuthBuilder)

    def test_create_payment_calls_requests_with_expected_params(self):
        data = self._get_dummy_payment()
        response = self.client.create_payment(data)
        assert_that(response.json().get("message")).is_equal_to("success")
        self.request_sender.assert_that_request_is_called_with(
            method="POST",
            url=paymob.PAYMOB_PAYMENT_URL,
            json=data,
            headers={"Authorization": "fake_headers"},
        )
        self.validator.assert_that_validation_is_called_with(data)

    def _get_dummy_payment(self):
        return {"amount": 2000, "currency": "EGP", "payment_methods": [158]}


class TestPaymobPaymentDataValidator(unittest.TestCase):
    def setUp(self):
        self.validator = paymob_validator.PaymobPaymentDataValidator()

    def test_validate_valid_payment_returns_none(self):
        data = self._get_dummy_payment()
        result = self.validator.validate(data)
        assert_that(result).is_none()

    def test_raises_required_input_error_when_amount_is_missing(self):
        data = self._get_dummy_payment()
        del data["amount"]
        with self.assertRaises(exceptions.RequiredInputError) as exc:
            self.validator.validate(data)
        assert_that(exc.exception.name).is_equal_to("amount")

    def test_raises_required_input_error_when_currency_is_missing(self):
        data = self._get_dummy_payment()
        del data["currency"]
        with self.assertRaises(exceptions.RequiredInputError) as exc:
            self.validator.validate(data)
        assert_that(exc.exception.name).is_equal_to("currency")

    def test_raises_required_input_error_when_payment_methods_is_missing(self):
        data = self._get_dummy_payment()
        del data["payment_methods"]
        with self.assertRaises(exceptions.RequiredInputError) as exc:
            self.validator.validate(data)
        assert_that(exc.exception.name).is_equal_to("payment_methods")

    def test_raises_invalid_input_error_when_amount_is_zero(self):
        data = self._get_dummy_payment()
        data["amount"] = 0
        with self.assertRaises(exceptions.InvalidInputError) as exc:
            self.validator.validate(data)
        assert_that(exc.exception.name).is_equal_to("amount")
        assert_that(exc.exception.value).is_equal_to(0)

    def test_raises_invalid_input_error_when_amount_is_not_a_number(self):
        data = self._get_dummy_payment()
        data["amount"] = "abc"
        with self.assertRaises(exceptions.InvalidInputError) as exc:
            self.validator.validate(data)
        assert_that(exc.exception.name).is_equal_to("amount")
        assert_that(exc.exception.value).is_equal_to("abc")

    def test_raises_invalid_input_error_when_amount_is_true(self):
        data = self._get_dummy_payment()
        data["amount"] = True
        with self.assertRaises(exceptions.InvalidInputError) as exc:
            self.validator.validate(data)
        assert_that(exc.exception.name).is_equal_to("amount")
        assert_that(exc.exception.value).is_equal_to(True)

    def test_raises_invalid_input_error_when_currency_is_not_egp(self):
        data = self._get_dummy_payment()
        data["currency"] = "USD"
        with self.assertRaises(exceptions.InvalidInputError) as exc:
            self.validator.validate(data)
        assert_that(exc.exception.name).is_equal_to("currency")
        assert_that(exc.exception.value).is_equal_to("USD")

    def test_raises_invalid_input_error_when_payment_methods_is_empty(self):
        data = self._get_dummy_payment()
        data["payment_methods"] = []
        with self.assertRaises(exceptions.InvalidInputError) as exc:
            self.validator.validate(data)
        assert_that(exc.exception.name).is_equal_to("payment_methods")
        assert_that(exc.exception.value).is_empty()

    def test_raises_invalid_input_error_when_payment_methods_is_not_a_list(self):
        data = self._get_dummy_payment()
        data["payment_methods"] = "abc"
        with self.assertRaises(exceptions.InvalidInputError) as exc:
            self.validator.validate(data)
        assert_that(exc.exception.name).is_equal_to("payment_methods")
        assert_that(exc.exception.value).is_equal_to("abc")

    def _get_dummy_payment(self):
        return {"amount": 2000, "currency": "EGP", "payment_methods": [158]}


class TestPaymobAuthBuilder(unittest.TestCase):
    def setUp(self):
        self.builder = paymob._PaymobAuthBuilder()

    def test_build_headers_includes_expected_auth_fields(self):
        with patch.dict(os.environ, {"PAYMOB_SECRET_KEY": "fake_key"}):
            headers = self.builder.build_headers()

        assert_that(headers["Content-Type"]).is_equal_to("application/json")
        assert_that(headers["Authorization"]).is_equal_to("Token fake_key")


class ValidatorDouble:
    def __init__(self):
        self._validate_called_with = None

    def validate(self, data):
        self._validate_called_with = data

    def assert_that_validation_is_called_with(self, data):
        assert_that(self._validate_called_with).is_equal_to(data)


class HeadersBuilderDouble:
    def build_headers(self):
        return {"Authorization": "fake_headers"}
