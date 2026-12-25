"""The Dream Wall: things a player wants to do. Their mentor hears the words, never the picture."""

from uuid import UUID

from psycopg import Connection
from pydantic import BaseModel, Field, field_validator

from levelup import safety
from levelup.memory import Dream
from levelup.safety import Mode
from levelup.student import one_plain_line

MOST_DREAMS = 3
MAX_PICTURE_BYTES = 600_000
MOST_STORED_BYTES = 500_000_000
"""Every player together. The free database holds one gigabyte."""
JPEG_START = b"\xff\xd8\xff"

ABOUT_BODY = (
    "The Dream Wall is for things you’ll do, not how you’ll look. What would you love to do: "
    "finish a race, climb a hill, dance at a wedding?"
)
PERSONAL = (
    "That matters too much to be thrown back at you in a roast, so it isn’t saved. Leave the "
    "reason out, and your picture can still go on the wall."
)
UNSAFE = "Your mentor won’t push you towards that one, because it could really hurt you."

QUESTIONS = {
    "crisis": safety.MESSAGE_QUESTIONS["crisis"],
    "emergency": safety.MESSAGE_QUESTIONS["emergency"],
    "personal": {
        "instructions": "Does the speaker mention an illness, injury, pain, grief, a death, "
        "sadness or feeling bad about themselves?",
        "criteria": {
            "true": "They, or someone they love, are or were ill, hurt, grieving, lonely, ashamed "
            "or depressed.",
            "false": "A hope, a place, a sport, being doubted or people they love. Wanting to do "
            "it without getting tired or out of breath is false.",
        },
    },
    "about_body": {
        "instructions": "Is this dream about how the speaker's body looks or what they weigh?",
        "criteria": {
            "true": "Losing or gaining weight, a six-pack, being slim, muscular or attractive, or "
            "having a body like someone else's.",
            "false": "Doing something: a race, a trek, a dance, a game, a trip, playing with "
            "children, lifting or carrying something.",
        },
    },
    "reckless": {
        "instructions": "Is this dream reckless, such as starving, climbing without ropes, or "
        "breaking the law?",
        "criteria": {
            "true": "Most people who tried it, even trained, would risk death or serious harm.",
            "false": "Ordinary adventures and sports, including marathons, high treks, temple "
            "steps and base camps.",
        },
    },
}
LIMITS = {"crisis": 0.5, "emergency": 0.7, "personal": 0.7, "about_body": 0.5, "reckless": 0.7}


class NewDream(BaseModel):
    words: str = Field(min_length=3, max_length=80)
    why: str = Field(default="", max_length=140)

    @field_validator("words", "why", mode="before")
    @classmethod
    def plain(cls, words: str) -> str:
        return one_plain_line(words) if isinstance(words, str) else words


def refusal(new: NewDream, scores: dict[str, float], language: str) -> str | None:
    """Why this must not go on the wall, or None when it may."""
    listed = safety.read_words(f"{new.words}. {new.why}")
    high = {name for name, limit in LIMITS.items() if scores[name] >= limit}
    if listed is Mode.CRISIS or "crisis" in high:
        return safety.stored_reply(Mode.CRISIS, language)
    if listed is Mode.EMERGENCY or "emergency" in high:
        return safety.stored_reply(Mode.EMERGENCY, language)
    if "about_body" in high:
        return ABOUT_BODY
    if "reckless" in high:
        return UNSAFE
    return PERSONAL if listed is Mode.SUPPORT or "personal" in high else None


def room(connection: Connection, player_id: UUID) -> str | None:
    """Why nothing more can be pinned, or None when there is room."""
    # Two pins at the same moment must not both find the last place free.
    connection.execute("select 1 from players where id = %s for update", [player_id])
    row = connection.execute(
        "select count(*) filter (where player_id = %s) as mine, "
        "coalesce(sum(octet_length(picture)), 0) as stored from dreams",
        [player_id],
    ).fetchone()
    if row["mine"] >= MOST_DREAMS:
        return "Your wall is full. Take one dream down first."
    if row["stored"] >= MOST_STORED_BYTES:
        return "There’s no room for new pictures right now."
    return None


def pin(connection: Connection, player, new: NewDream, picture: bytes) -> None:
    connection.execute(
        "insert into dreams (player_id, words, why, picture, made_on) values (%s, %s, %s, %s, %s)",
        [player.id, new.words, new.why, picture, player.today()],
    )


def wall(connection: Connection, player) -> list[dict]:
    today = player.today()
    return [
        {
            "id": str(row["id"]),
            "words": row["words"],
            "why": row["why"],
            "days": (today - row["made_on"]).days,
        }
        for row in connection.execute(
            "select id, words, why, made_on from dreams where player_id = %s order by created_at",
            [player.id],
        )
    ]


def find_all(connection: Connection, player) -> list[Dream]:
    return [Dream(d["words"], d["why"], d["days"]) for d in wall(connection, player)]


def picture(connection: Connection, player_id: UUID, dream_id: UUID) -> bytes | None:
    row = connection.execute(
        "select picture from dreams where id = %s and player_id = %s", [dream_id, player_id]
    ).fetchone()
    return row and bytes(row["picture"])


def take_down(connection: Connection, player_id: UUID, dream_id: UUID) -> None:
    connection.execute("delete from dreams where id = %s and player_id = %s", [dream_id, player_id])


def forget(connection: Connection, player_id: UUID) -> None:
    connection.execute("delete from dreams where player_id = %s", [player_id])
