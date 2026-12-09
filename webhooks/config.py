import os


class WebhookConfig:
    @property
    def webhook_url(self) -> str:
        return os.environ['WEBHOOK_URL']
