from dataclasses import dataclass, field
from datetime import datetime, timezone

MESSAGE_TYPE = "message"
ADAPTIVE_CARD_TYPE = "AdaptiveCard"
ADAPTIVE_CARD_CONTENT_TYPE = "application/vnd.microsoft.card.adaptive"
ADAPTIVE_CARD_SCHEMA_URL = "http://adaptivecards.io/schemas/adaptive-card.json"
ADAPTIVE_CARD_VERSION = "1.4"
FACT_SET_TYPE = "FactSet"


@dataclass
class WebhookPayload:
    event: str
    sent_by: str
    sent_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_json_dict(self) -> dict:
        return {
            "type": MESSAGE_TYPE,
            "attachments": [
                {
                    "contentType": ADAPTIVE_CARD_CONTENT_TYPE,
                    "contentUrl": None,
                    "content": {
                        "$schema": ADAPTIVE_CARD_SCHEMA_URL,
                        "type": ADAPTIVE_CARD_TYPE,
                        "version": ADAPTIVE_CARD_VERSION,
                        "body": [{"type": FACT_SET_TYPE, "facts": self._facts()}],
                    },
                }
            ],
        }

    def _facts(self) -> list[dict]:
        return [
            {"title": "Event", "value": self.event},
            {"title": "Sent by", "value": self.sent_by},
            {"title": "Sent at", "value": self.sent_at.isoformat()},
        ]
