import unittest
from unittest import mock
from datetime import datetime, timezone

import requests
from assertpy import assert_that

import webhooks.config as webhook_config
import webhooks.payload as webhook_payload
import webhooks.send_webhook as send_webhook
from tests.doubles.requests import RequestSenderDouble

WEBHOOK_URL = "https://webhook.test/invoke?sig=dummy"


class ConfigDouble:
    webhook_url = WEBHOOK_URL

    def validate_required_fields(self):
        pass


class TestWebhookSender(unittest.TestCase):
    def test_send_posts_payload_as_json_to_configured_url(self):
        requester = RequestSenderDouble(status_code=202)
        sender = send_webhook.WebhookSender(ConfigDouble(), requester)
        payload = self._get_dummy_payload()
        sender.send(payload)
        requester.assert_that_request_is_called_with(
            "POST",
            WEBHOOK_URL,
            json=payload.to_json_dict(),
            timeout=send_webhook.TIMEOUT_SECONDS,
        )

    def test_send_returns_none_when_accepted(self):
        sender = send_webhook.WebhookSender(ConfigDouble(), RequestSenderDouble(status_code=202))
        assert_that(sender.send(self._get_dummy_payload())).is_none()

    def test_raises_delivery_error_with_status_and_body_when_rejected(self):
        requester = RequestSenderDouble(status_code=400, text="schema mismatch")
        sender = send_webhook.WebhookSender(ConfigDouble(), requester)
        with self.assertRaises(send_webhook.WebhookDeliveryError) as exc:
            sender.send(self._get_dummy_payload())
        assert_that(exc.exception.status_code).is_equal_to(400)
        assert_that(exc.exception.body).is_equal_to("schema mismatch")

    def test_raises_delivery_error_when_upstream_is_down(self):
        requester = RequestSenderDouble(status_code=503)
        sender = send_webhook.WebhookSender(ConfigDouble(), requester)
        with self.assertRaises(send_webhook.WebhookDeliveryError) as exc:
            sender.send(self._get_dummy_payload())
        assert_that(exc.exception.status_code).is_equal_to(503)

    def test_error_message_does_not_contain_the_url(self):
        sender = send_webhook.WebhookSender(ConfigDouble(), RequestSenderDouble(status_code=400))
        with self.assertRaises(send_webhook.WebhookDeliveryError) as exc:
            sender.send(self._get_dummy_payload())
        assert_that(str(exc.exception)).does_not_contain("sig=")

    def test_uses_real_dependencies_when_none_injected(self):
        with mock.patch.dict("os.environ", {"WEBHOOK_URL": WEBHOOK_URL}):
            sender = send_webhook.WebhookSender()
        assert_that(sender._config).is_instance_of(webhook_config.WebhookConfig)
        assert_that(sender._requester).is_equal_to(requests)

    def _get_dummy_payload(self):
        return webhook_payload.WebhookPayload(
            event="payment.succeeded",
            sent_by="tester",
            sent_at=datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc),
        )


class TestWebhookConfig(unittest.TestCase):
    def test_raises_when_webhook_url_is_missing(self):
        with mock.patch.dict("os.environ", clear=True):
            with self.assertRaises(ValueError):
                webhook_config.WebhookConfig().validate_required_fields()

    def test_raises_when_webhook_url_is_empty(self):
        with mock.patch.dict("os.environ", {"WEBHOOK_URL": ""}):
            with self.assertRaises(ValueError):
                webhook_config.WebhookConfig().validate_required_fields()

    def test_accepts_configured_webhook_url(self):
        with mock.patch.dict("os.environ", {"WEBHOOK_URL": WEBHOOK_URL}):
            webhook_config.WebhookConfig().validate_required_fields()


class TestWebhookPayload(unittest.TestCase):
    def test_sent_at_defaults_to_current_utc_time(self):
        payload = webhook_payload.WebhookPayload(event="payment.succeeded", sent_by="tester")
        assert_that(payload.sent_at.tzinfo).is_equal_to(timezone.utc)

    def test_to_json_dict_is_a_teams_message_with_an_adaptive_card(self):
        payload = webhook_payload.WebhookPayload(
            event="payment.succeeded",
            sent_by="tester",
            sent_at=datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc),
        )
        body = payload.to_json_dict()
        assert_that(body["type"]).is_equal_to("message")
        attachment = body["attachments"][0]
        assert_that(attachment["contentType"]).is_equal_to("application/vnd.microsoft.card.adaptive")
        assert_that(attachment["content"]["type"]).is_equal_to("AdaptiveCard")
        assert_that(attachment["content"]["body"][0]["facts"]).is_equal_to([
            {"title": "Event", "value": "payment.succeeded"},
            {"title": "Sent by", "value": "tester"},
            {"title": "Sent at", "value": "2026-12-09T10:00:00+00:00"},
        ])
