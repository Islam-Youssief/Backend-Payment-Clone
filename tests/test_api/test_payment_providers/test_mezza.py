import hashlib
import os
import unittest
from unittest.mock import patch

from assertpy import assert_that

import api.payment_providers.mezza as mezza
import api.services.requests_service as requests_service
import tests.doubles.requests as requests_doubles


SAMPLE_REQUEST = {
    "amount": 100,
    "currency": "EGP",
    "country": "EG",
    "payment_method_id": "EW",
    "payment_method_flow": "REDIRECT",
    "payer": {"name": "Manoura"},
    "order_id": "ORDER_123",
    "description": "Tshirt",
    "notification_url": "http://localhost/webhook",
    "callback_url": "http://localhost/callback",
}


class TestMeezaPayload(unittest.TestCase):

    def test_maps_unified_request_to_meeza_payment(self):
        payload = mezza.to_payload({"amount": 100, "currency": "EGP", "customerName": "Jane Doe"}, 'ref-1')
        assert_that(payload).is_equal_to({
            "amount": 100,
            "currency": "EGP",
            "country": "EG",
            "payment_method_id": "EW",
            "payment_method_flow": "REDIRECT",
            "payer": {"name": "Jane Doe"},
            "order_id": "ref-1",
            "description": "Online payment",
            "notification_url": "http://localhost/webhook",
            "callback_url": "http://localhost/callback",
        })

    def test_payer_is_empty_without_a_customer_name(self):
        payload = mezza.to_payload({"amount": 100, "currency": "EGP"}, 'ref-1')
        assert_that(payload['payer']).is_equal_to({})


class TestMezzaClient(unittest.TestCase):

    def setUp(self):
        self.request_sender = requests_doubles.RequestSenderDouble(json={'message': 'success'})
        self.headers_builder = HeadersBuilderDouble()
        self.client = mezza.MezzaClient('lcl', self.request_sender, self.headers_builder)

    def test_client_uses_real_if_doubles_are_not_sent(self):
        client_without_doubles = mezza.MezzaClient('prd')
        assert_that(client_without_doubles._request_sender).is_instance_of(requests_service.RequestsWrapper)
        assert_that(client_without_doubles._headers_builder).is_instance_of(mezza._MeezaAuthBuilder)

    def test_create_payment_calls_requests_with_expected_params(self):
        response = self.client.create_payment(SAMPLE_REQUEST)
        assert_that(response.json().get('message')).is_equal_to('success')
        self.request_sender.assert_that_request_is_called_with(
            method='POST',
            url=mezza.MEZZA_PAYMENT_URL,
            json=SAMPLE_REQUEST,
            headers={'Authorization': 'fake_headers'}
        )
        self.headers_builder.assert_that_build_headers_is_called_with(data=SAMPLE_REQUEST)


class TestMeezaAuthBuilder(unittest.TestCase):

    def setUp(self):
        self.builder = mezza._MeezaAuthBuilder()

    def test_build_headers_includes_expected_auth_fields(self):
        with patch.dict(os.environ, {'MEZZA_LOGIN': 'fake_login', 'MEZZA_TRANS_KEY': 'fake_trans_key'}, clear=False):
            headers = self.builder.build_headers({'amount': 100})

        assert_that(headers['X-Login']).is_equal_to('fake_login')
        assert_that(headers['X-Trans-Key']).is_equal_to('fake_trans_key')
        assert_that(headers['Content-Type']).is_equal_to('application/json')
        assert_that(headers['X-Date']).is_not_empty()
        expected_signature = hashlib.sha256(
            'fake_loginfake_trans_key100'.encode('utf-8')
        ).hexdigest()
        assert_that(headers['Authorization']).is_equal_to(expected_signature)


class HeadersBuilderDouble:
    def __init__(self):
        self._build_headers_called_with = None

    def build_headers(self, data=None):
        self._build_headers_called_with = data
        return {'Authorization': 'fake_headers'}

    def assert_that_build_headers_is_called_with(self, data):
        assert_that(self._build_headers_called_with).is_equal_to(data)


