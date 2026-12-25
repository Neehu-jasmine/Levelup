"""The roast card: one short roast a player can post, written only from the excuse itself.

The full reply is never shared. It may quote their goal, promise or dream, and those are theirs.
"""

from levelup.safety import Mode, Reading

LONGEST_LINE = 170
PERSONAL_THRESHOLD = 0.5

PERSONAL = {
    "personal": {
        "instructions": "Does the speaker mention a private trouble, or a person by name?",
        "criteria": {
            "true": "Illness, hospital, pregnancy, grief, a break-up, a fight at home, money "
            "trouble, losing a job, a person's name, an address or a phone number.",
            "false": "An everyday reason: time, work, study, weather, sleep, mood, laziness, "
            "tomorrow, guests, noise, a match, a serial, or having no gym or shoes.",
        },
    }
}


def can_be_posted(reading: Reading, scores: dict[str, float]) -> bool:
    """Only an everyday excuse becomes a card. A support reply never does."""
    return reading.mode is Mode.COACH and reading.excuse and scores["personal"] < PERSONAL_THRESHOLD


def fits(line: str) -> bool:
    return 0 < len(line) <= LONGEST_LINE
