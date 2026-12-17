import os


class WebhookConfig:
    @property
    def webhook_url(self) -> str:
        return os.environ.get('WEBHOOK_URL', '')

    def validate_required_fields(self):
        if not self.webhook_url:
            raise ValueError("WEBHOOK_URL is required in the environment variables.")
