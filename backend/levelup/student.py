from dataclasses import dataclass, field

from levelup.memory import Dream, Memory, Promise

FINAL_BOSS = 4


@dataclass(frozen=True)
class Student:
    """What a mentor is told about the person they are talking to."""

    nickname: str
    language: str
    roast_level: int
    goal: str
    cheer: bool = False
    """They want to be cheered on, so nothing is roasted, whatever the roast level says."""
    days_since_training: int = 0
    unfinished_mission: str | None = None
    mission_minutes: int = 0
    twist: str | None = None
    """The excuse they just used, when code has changed today's mission to remove it."""
    first_step: str | None = None
    """One small thing to dare them to do, if they have no mission. None picks one at random."""
    resting: bool = False
    """Told us today that they are hurt, ill or worn out. No excuse is roasted until tomorrow."""
    memory: Memory = field(default_factory=Memory)
    report: str = ""
    """Today's plan and their record, for when they ask."""
    promise: Promise | None = None
    """Their New Year promise."""
    dream: Dream | None = None
    """One of the dreams on their wall, picked by code."""


def one_plain_line(words: str) -> str:
    """A player's own words, unable to pass for another line or quotation in an instruction."""
    return " ".join(words.replace("«", " ").replace("»", " ").split())
