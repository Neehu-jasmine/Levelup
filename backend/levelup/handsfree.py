"""Today's mission with the phone lying somewhere: a few spoken words run it from start to finish.

The clock and the place in the mission belong to the browser, so every order says where the player
is and nothing is kept here. As in the gym (live.py), Sarvam 105B only works out what was meant.
"""

import re
from dataclasses import dataclass
from typing import Literal

from psycopg import Connection
from pydantic import BaseModel, Field

from levelup import progression
from levelup.languages import LANGUAGES
from levelup.live import HURT_ORDER, MUSIC, MUSIC_ORDERS, RATING, Line, Order, Outcome, script

LINES = {"hands-free": "hands_free", "how-hard": "finish", "too-loud": "too_loud"}
"""What the mentor says without being asked, by its name in the coach's recordings."""
MORE_SECONDS = 30

ORDERS = """You turn what somebody says while they exercise into one order for an app. The app \
leads them through timed exercises and their phone is out of reach. They speak {language}, often \
mixed with English, and the words come from speech recognition, so expect small mistakes. Answer \
with one line of JSON and nothing else:
{{"do": "...", "effort": null}}

"do" is one of:
- "skip": they are done with this exercise or this rest, or want the next one now.
- "previous": they want to go back to the exercise before.
- "again": they want to start this exercise over.
- "more_time": they want a longer rest or more time.
- "pause": wait, one minute, hold on, stop the clock.
- "resume": carry on, they are back or ready.
- "repeat": they ask how the exercise is done, or what they have to do now.
- "remaining": they ask how much is left, or how long.
- "next": they ask what comes after this one.
- "xp": they ask how much XP or how many points this earns.
- "finish": they want to end the whole workout now. Complaining, or putting the rest off until \
later, is "chat".
{music}
{rating}{hurt}
- "chat": anything else said to their coach: an excuse, a complaint, a question or \
a feeling.
- "noise": a fragment, song or somebody else's talk that is not meant for the coach.

They are at: {current}. {state}"""

PLAIN = {
    "skip": "next|next one|next exercise|done|skip|skip it|नेक्स्ट|अगला|నెక్స్ట్|తర్వాత",
    "pause": "pause|wait|stop|hold on|रुको|పాజ్|ఆగు",
    "resume": "resume|continue|carry on|ready|i am ready|i'm ready",
    "xp": "how much xp|how much xp did i earn",
    "finish": "end the workout|end my workout|stop the workout|finish the workout"
    "|i want to end the workout|i want to stop the workout",
    "music_off": "music off|stop the music|stop music",
    "music_on": "music on|play music|play the music",
    "music_next": "change the music|change music|next song|change the song",
}
"""Bare orders that can only mean one thing. They need no model, so they work at once."""


class Place(BaseModel):
    """Where the player is, as the browser counts it."""

    at: int = Field(ge=0, le=200)
    phase: Literal["work", "rest", "over"]
    left: int = Field(ge=0, le=3600)
    """Seconds of this exercise or rest."""
    running: bool = True


class Turn(Place):
    text: str = Field(min_length=1, max_length=300)


@dataclass(frozen=True)
class Scene:
    steps: list[dict]
    place: Place

    @property
    def shown(self) -> int:
        """During a rest this is the exercise that comes next, as on the screen."""
        return min(self.place.at + (self.place.phase == "rest"), len(self.steps) - 1)

    @property
    def current(self) -> dict:
        return self.steps[self.shown]

    @property
    def later(self) -> list[dict]:
        return self.steps[self.shown + 1 :]

    @property
    def minutes(self) -> int:
        """Until the end, never less than one."""
        steps = self.steps[self.place.at + 1 :]
        # The rest after the current exercise counts too, unless it is running already.
        rest = self.steps[self.place.at]["rest"] if self.place.phase == "work" else 0
        seconds = self.place.left + rest + sum(step["seconds"] + step["rest"] for step in steps)
        return max(1, round(seconds / 60))


def scene_of(connection: Connection, player, mission_id, place: Place) -> Scene | None:
    """None unless this is a mission of theirs that has begun and is not over."""
    row = connection.execute(
        "select plan from missions where id = %s and player_id = %s "
        "and started_at is not null and completed_at is null",
        [mission_id, player.id],
    ).fetchone()
    if row is None or place.at >= len(row["plan"]):
        return None
    return Scene(row["plan"], place)


def plain(text: str, scene: Scene) -> Order | None:
    """An order in so few words that it needs no model."""
    if scene.place.phase == "over":
        return None
    bare = re.sub(r"[.,!?।]+", "", text).strip().lower()
    return next((Order(do=do) for do, said in PLAIN.items() if bare in said.split("|")), None)


def orders(scene: Scene, language: str) -> str:
    over = scene.place.phase == "over"
    if over:
        state = "All exercises are finished, and the app has just asked how hard it was."
    elif scene.place.phase == "rest":
        state = f"They are resting before it, with {scene.place.left} seconds left."
    else:
        state = f"{scene.place.left} seconds of it are left."
    if not scene.place.running and not over:
        state += " The clock is paused."
    return ORDERS.format(
        language=f"{language} ({LANGUAGES[language].code})",
        music=MUSIC_ORDERS,
        hurt=HURT_ORDER,
        rating=f"{RATING}\n" if over else "",
        current=scene.current["name"],
        state=state,
    )


def facts(scene: Scene, how: dict[str, str]) -> str:
    """What the mentor may say about the mission when somebody just talks to them."""
    current, place = scene.current, scene.place
    if place.phase == "over":
        return "They have just finished every exercise of today's mission."
    doing = "resting before" if place.phase == "rest" else "doing"
    lines = [
        f"They are in the middle of today's mission, {doing} {current['name']}. "
        f"Seconds left of this: {place.left}.",
        f"How it is done: {how[current['name']]}",
        f"Exercises after it: {len(scene.later)}. Minutes to the end: {scene.minutes}.",
    ]
    if scene.later:
        lines.append(f"After it comes {scene.later[0]['name']}.")
    return " ".join(lines)


def carry_out(scene: Scene, order: Order) -> Outcome:
    """What the browser has to do now, and the fixed words that go with it."""
    what, over = order.do, scene.place.phase == "over"
    if what in MUSIC:
        return Outcome({"do": "music", "change": MUSIC[what]})
    if over:
        if what == "rate" and order.effort:
            return Outcome({"do": "rate", "effort": order.effort})
        return Outcome({"do": "none"}, (Line("finish"),))
    if what in ("skip", "previous", "again"):
        # The coach calls out the name of the exercise that comes up.
        return Outcome({"do": what})
    if what == "more_time":
        line = Line("more_time", {"seconds": MORE_SECONDS})
        return Outcome({"do": "more_time", "seconds": MORE_SECONDS}, (line,))
    if what == "pause":
        return Outcome({"do": "pause"}, (Line("paused"),))
    if what == "resume":
        return Outcome({"do": "resume"}, (Line("resumed"),))
    if what == "repeat":
        return Outcome({"do": "how", "exercise": scene.current["name"]})
    if what == "remaining":
        values = {"exercises": len(scene.later) + 1, "minutes": scene.minutes}
        return Outcome({"do": "none"}, (Line("mission_left", values),))
    if what == "next":
        if not scene.later:
            return Outcome({"do": "none"}, (Line("no_next"),))
        return Outcome({"do": "none"}, (Line("then", {"name": scene.later[0]["name"]}),))
    if what == "xp":
        planned = sum(step["seconds"] + step["rest"] for step in scene.steps)
        xp = progression.mission_xp(planned, planned)
        return Outcome({"do": "none"}, (Line("mission_xp", {"xp": xp}),))
    if what == "finish":
        return Outcome({"do": "finish"}, (Line("finish"),))
    return Outcome({"do": "none"})


def words(line: str, language: str) -> str | None:
    return script()[language][LINES[line]] if line in LINES else None
