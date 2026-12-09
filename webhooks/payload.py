from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class WebhookPayload:
    event: str
    sent_by: str
    sent_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_json_dict(self) -> dict:
        return {
            "event": self.event,
            "sent_by": self.sent_by,
            "sent_at": self.sent_at.isoformat(),
        }
