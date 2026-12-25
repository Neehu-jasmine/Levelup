from dataclasses import dataclass

FINAL_BOSS = 4


@dataclass(frozen=True)
class Student:
    """What a mentor is told about the person they are talking to."""

    nickname: str
    language: str
    roast_level: int
    goal: str
    days_since_training: int = 0
    unfinished_mission: str | None = None
    mission_minutes: int = 0
    broken_promise: str | None = None
    resting: bool = False
    """Told us today that they are hurt, ill or worn out. No excuse is roasted until tomorrow."""
