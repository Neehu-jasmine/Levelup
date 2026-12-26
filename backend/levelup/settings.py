from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    sarvam_api_key: str = ""
    database_url: str = "postgresql://levelup:levelup@localhost:5432/levelup"
    secure_cookies: bool = False
    """Set to true when the app is served over HTTPS."""
    turns_per_player_per_day: int = 40
    turns_per_day: int = 400
    """Every player together. At about ₹0.75 a turn this caps a day near ₹300."""
    live_turns_per_player_per_day: int = 120
    live_turns_per_day: int = 600
    """Spoken orders during workouts. They are cheaper, and one workout needs about forty."""
    turns_per_guest_per_day: int = 10
    guest_turns_per_day: int = 150
    """Every visitor without a character together."""
    characters_per_address_per_day: int = 40
    """A whole classroom behind one college connection still fits."""
    characters_per_day: int = 2000


@lru_cache
def get_settings() -> Settings:
    return Settings()
