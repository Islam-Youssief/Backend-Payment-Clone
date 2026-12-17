import os
import unittest
from unittest.mock import patch

from assertpy import assert_that

import api.payment_providers.paymob as paymob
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


class TestPaymobPaymentClient(unittest.TestCase):
    def setUp(self):
        self.request_sender = requests_doubles.RequestSenderDouble(json={"message": "success"})
        self.headers_builder = HeadersBuilderDouble()
        self.client = paymob.PaymobClient("lcl", self.request_sender, self.headers_builder)

    def test_client_uses_real_collaborators_if_doubles_are_not_sent(self):
        client = paymob.PaymobClient("prd")
        assert_that(client._request_sender).is_instance_of(requests_service.RequestsWrapper)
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


class HeadersBuilderDouble:
    def build_headers(self):
        return {"Authorization": "fake_headers"}
