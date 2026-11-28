from dataclasses import dataclass


@dataclass
class Config:
    google_user_creds: dict

    def has_google_creds(self) -> bool:
        # expires_at относится к access token, он обновляется через refresh (on_creds_refreshed),
        # поэтому проверяем только наличие сохранённых кредов.
        return bool(self.google_user_creds)
