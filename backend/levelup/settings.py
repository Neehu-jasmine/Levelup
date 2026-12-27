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
    render_external_url: str = ""
    """Set by Render itself. The app visits this address to stay awake."""
    keep_awake: bool = True
    """Uses about 744 of Render's 750 free hours a month, so only one free service can do it."""
    feedback_key: str = ""
    """Opens /inbox, where the maker reads the players' feedback. Without one it stays shut."""
    turns_per_player_per_day: int = 40
    turns_per_day: int = 400
    """Every player together. At about ₹0.75 a turn this caps a day near ₹300."""
    live_turns_per_player_per_day: int = 120
    live_turns_per_day: int = 600
    """Spoken orders during workouts. They are cheaper, and one workout needs about forty."""
    turns_per_guest_per_day: int = 20
    guest_turns_per_day: int = 150
    """Every visitor without a character together."""
    sarvam_agents_key: str = ""
    """Only needed when the key above does not work for Voice Agents."""
    sarvam_agents_org: str = "01a2a245-44ed-73e9-9b8d-0367f7b17819"
    sarvam_agents_space: str = "01a2a245-44f2-71af-906d-a7d2daf0aee3"
    sarvam_agents_app: str = "LEVELUP-Men-c8fd51a1-2125"
    """Where the mentor's agent lives. They are addresses, not secrets."""
    calls_per_player_per_day: int = 2
    calls_per_day: int = 12
    """Live calls cost ₹3.50 a started minute, so a day stays under ₹130."""
    sarvam_cowork_key: str = ""
    """Only needed when the first key does not work for Managed Agents."""
    sarvam_scout: str = "01MARWMKXT7BH6Y4VVGG1NWGD9"
    """The Scout that scripts/make_scout.py made."""
    scouts_per_player_per_day: int = 3
    scouts_per_day: int = 30
    """New searches. A city that was searched in the last three days costs nothing."""
    sarvam_cowork_url: str = "https://chat.sarvamclaw.sarvam.ai"
    characters_per_address_per_day: int = 40
    """A whole classroom behind one college connection still fits."""
    characters_per_day: int = 2000


@lru_cache
def get_settings() -> Settings:
    return Settings()
