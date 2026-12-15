import sys
from http import HTTPStatus

import requests

from api.notifications.config import WebhookConfig
from api.notifications.payload import WebhookPayload

TIMEOUT_SECONDS = 10
EVENT_NAME = "Testing webhook"
SENT_BY = "Testing webhook sender"


class WebhookDeliveryError(Exception):
    def __init__(self, status_code: int, body: str):
        super().__init__(f"Webhook rejected with status {status_code}: {body}")
        self.status_code = status_code
        self.body = body


class WebhookSender:
    def __init__(self, config: WebhookConfig | None = None, requester=None):
        self._config = config or WebhookConfig()
        self._requester = requester or requests

    def send(self, payload: WebhookPayload) -> None:
        self._config.validate_required_fields()
        response = self._requester.request(
            "POST",
            self._config.webhook_url,
            json=payload.to_json_dict(),
            timeout=TIMEOUT_SECONDS,
        )
        if not HTTPStatus.OK <= response.status_code < HTTPStatus.MULTIPLE_CHOICES:
            raise WebhookDeliveryError(response.status_code, response.text)


def main() -> None:
    payload = WebhookPayload(event=EVENT_NAME, sent_by=SENT_BY)
    try:
        WebhookSender().send(payload)
    except WebhookDeliveryError as error:
        sys.exit(f"Webhook not delivered: {error}")
    except requests.RequestException as error:
        sys.exit(f"Webhook not delivered: {type(error).__name__}")


if __name__ == "__main__":
    main()
