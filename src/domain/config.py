from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo


@dataclass
class Config:
    google_creds: dict

    def is_google_valid(self, time_zone: str) -> bool:
        now = datetime.now(tz=ZoneInfo(time_zone))
        expires_at: str | None = self.google_creds.get('expires_at')
        if expires_at is None:
            return False
        expires = datetime.fromisoformat(expires_at).replace(tzinfo=ZoneInfo('UTC'))
        return expires > now
