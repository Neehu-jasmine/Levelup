"""The mentor beside a player during a gym workout: spoken orders in, real changes out.

Sarvam 105B only works out what somebody meant. Code decides what happens, keeps the log and picks
the fixed words that answer an order. Nothing is written to the log before the player says yes.
"""

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from functools import lru_cache
from typing import Literal

import yaml
from psycopg import Connection
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field, ValidationError

from levelup import coach, gym, progression, training
from levelup.languages import LANGUAGES
from levelup.settings import BACKEND_DIR

Do = Literal[
    "log", "undo", "next", "skip", "remaining", "repeat", "rest", "stop_rest",
    "xp", "finish", "busy", "yes", "no", "hurt", "chat", "noise",
    "music_on", "music_off", "music_next", "louder", "softer", "rate",
    "previous", "again", "more_time", "pause", "resume",
]  # fmt: skip
"""Everything that can be asked in a workout. The last five are only for missions: handsfree.py."""
MUSIC = {
    "music_on": "on",
    "music_off": "off",
    "music_next": "next",
    "louder": "louder",
    "softer": "softer",
}
PENDING_LASTS = timedelta(minutes=3)
REMEMBERED = 3
MOST_SETS = 12

MUSIC_ORDERS = """- "music_on", "music_off": they want the app's music to play, or to stop.
- "music_next": they want other music.
- "louder", "softer": they want the music louder, or quieter."""
HURT_ORDER = """- "hurt": something hurts, or they cry out and name a part of their body: "oh, my \
knees", "ah, my back". Asking what to do with a part of the body is "repeat", and tired or burning \
muscles are "chat"."""
RATING = """- "rate": they say how hard it was. Then "effort" is 1 for very easy, 2 for easy, 3 \
for just right, 4 for hard and 5 for too hard."""

ORDERS = """You turn what somebody says during a gym workout into one order for an app. They speak \
{language}, often mixed with English, and the words come from speech recognition, so expect small \
mistakes. Answer with one line of JSON and nothing else:
{{"do": "...", "reps": null, "weight": null, "exercise": null, "equipment": null, "effort": null}}

"do" is one of:
- "log": they finished a set, or say the repetitions, seconds or kilograms of one.
- "undo": they say the last saved set was wrong and must be deleted from the log. Not \
wanting to do a set is "chat".
- "next": they ask what the next exercise is.
- "skip": they want to leave this exercise and go on to another.
- "remaining": they ask how much is left.
- "repeat": they want to hear how to do the exercise, or hear it again.
- "rest": they want the rest timer started.
- "stop_rest": they want the timer stopped, or say they are ready.
- "xp": they ask about XP or points.
- "finish": they want to end the whole workout.
- "busy": the equipment they need is taken or being used by somebody else, or isn't there.
{music}
- "yes" or "no": they answer the question below. Only when there is one.
{hurt}
- "chat": anything else said to their coach: an excuse, a complaint, a question or a feeling.
- "noise": a fragment, song or somebody else's talk that is not meant for the coach.

"reps" is how many repetitions, or how many seconds for an exercise that is held. "weight" is \
kilograms. Use a number only if they said it, written in digits, and null if they did not. \
"exercise" is null unless they name one, and then exactly as in the list. "equipment" is only for \
"busy": the piece they mean, exactly as in this list: {equipment}. Null if they name none of them.

Exercises today: {exercises}.
They are at: {current}.
{question}"""
ASKED = """The app has just asked them to confirm this: {pending}. If they agree, the order is \
"yes". If they refuse, it is "no". If they correct a number, it is "log" with the new number."""
HALF_ASKED = """The app has just asked how many {unit} they did{weight}. A number alone is the \
answer: "log" with that number in "reps"."""
RATE_ASKED = """The workout is over and the app has just asked how hard it was. One more order is \
possible now:
"""


class Order(BaseModel):
    do: Do
    reps: int | None = Field(default=None, ge=1, le=600)
    weight: float | None = Field(default=None, ge=0, le=500)
    exercise: str | None = None
    equipment: str | None = None
    effort: int | None = Field(default=None, ge=1, le=5)


NOT_CLEAR = Order(do="chat")


class LiveTurn(BaseModel):
    text: str = Field(min_length=1, max_length=300)
    exercise: str = Field(max_length=60)
    """The one on the player's screen."""


@dataclass(frozen=True)
class Scene:
    """The workout as it is while somebody speaks."""

    exercises: list[dict]
    done: dict[str, int]
    """Sets logged so far, by exercise."""
    current: dict
    pending: dict | None
    talk: tuple[tuple[str, str], ...]
    last: dict | None
    """The set logged last."""

    def left(self, exercise: dict) -> int:
        return max(0, exercise["sets"] - self.done.get(exercise["name"], 0))

    @property
    def sets_left(self) -> int:
        return sum(self.left(exercise) for exercise in self.exercises)

    @property
    def following(self) -> dict | None:
        """The next exercise with work left, after the current one and then from the start."""
        names = [exercise["name"] for exercise in self.exercises]
        at = names.index(self.current["name"])
        later = [*self.exercises[at + 1 :], *self.exercises[:at]]
        return next((exercise for exercise in later if self.left(exercise)), None)

    def named(self, name: str | None) -> dict:
        return next((e for e in self.exercises if e["name"] == name), self.current)


@dataclass(frozen=True)
class Line:
    """One fixed sentence with its numbers, or None for `key` when the mentor has to improvise."""

    key: str
    values: dict = field(default_factory=dict)

    def said(self, language: str) -> str:
        return script()[language][self.key].format(**self.values)


@dataclass(frozen=True)
class Outcome:
    action: dict
    """What the app has to do: show a question, start the timer, open another exercise."""
    lines: tuple[Line, ...] = ()


@lru_cache
def script() -> dict[str, dict[str, str]]:
    return yaml.safe_load((BACKEND_DIR / "live.yaml").read_text(encoding="utf-8"))


# Understanding


def orders(scene: Scene, language: str) -> str:
    spoken = LANGUAGES[language]
    pending, question = scene.pending, "The app has asked them nothing."
    if pending and pending["kind"] == "undo":
        question = ASKED.format(pending="taking back their last set")
    elif pending and pending["kind"] == "swap":
        question = ASKED.format(pending=f"doing {pending['to']} instead of {pending['exercise']}")
    elif pending and pending["kind"] == "rate":
        question = RATE_ASKED + RATING
    elif pending and pending["reps"] is None:
        weight = "" if pending["weight"] is None else f" with {pending['weight']:g} kilos"
        unit = "seconds" if gym.BY_NAME[pending["exercise"]].held else "repetitions"
        question = HALF_ASKED.format(unit=unit, weight=weight)
    elif pending:
        question = ASKED.format(pending=in_words(pending))
    return ORDERS.format(
        language=f"{language} ({spoken.code})",
        exercises=", ".join(exercise["name"] for exercise in scene.exercises),
        current=scene.current["name"],
        equipment=", ".join(gym.BY_NAME[scene.current["name"]].stations) or "none",
        question=question,
        music=MUSIC_ORDERS,
        hurt=HURT_ORDER,
    )


def in_words(pending: dict) -> str:
    unit = "seconds" if gym.BY_NAME[pending["exercise"]].held else "repetitions"
    weight = f" with {pending['weight']:g} kilos" if pending["weight"] else ""
    return f"{pending['exercise']}, {pending['reps']} {unit}{weight}"


def read_order(answer: str) -> Order:
    """The model's answer, or plain talk if it isn't an order that can be carried out."""
    found = re.search(r"\{.*\}", answer, re.S)
    try:
        return Order.model_validate(json.loads(found.group())) if found else NOT_CLEAR
    except (ValueError, ValidationError):
        return NOT_CLEAR


# The workout


def scene_of(connection: Connection, player, workout_id, current: str, now: datetime):
    """None if the workout isn't open any more."""
    row = connection.execute(
        "select exercises, live from workouts where id = %s and player_id = %s "
        "and finished_at is null for update",
        [workout_id, player.id],
    ).fetchone()
    if row is None:
        return None
    sets = connection.execute(
        "select exercise, number, reps, weight_kg from workout_sets where workout_id = %s "
        "order by logged_at, number",
        [workout_id],
    ).fetchall()
    done: dict[str, int] = {}
    for one in sets:
        done[one["exercise"]] = done.get(one["exercise"], 0) + 1
    exercises = row["exercises"]
    pending = row["live"].get("pending")
    if pending and now - datetime.fromisoformat(pending["at"]) > PENDING_LASTS:
        pending = None
    return Scene(
        exercises=exercises,
        done=done,
        current=next((e for e in exercises if e["name"] == current), exercises[0]),
        pending=pending,
        talk=tuple(tuple(pair) for pair in row["live"].get("talk", [])),
        last=sets[-1] if sets else None,
    )


def remember(connection: Connection, workout_id, **changes) -> None:
    connection.execute(
        "update workouts set live = live || %s where id = %s", [Jsonb(changes), workout_id]
    )


def carry_out(
    connection: Connection, player, workout_id, scene: Scene, order: Order, now: datetime
) -> Outcome:
    """Does what was asked. Only a yes ever changes the log."""
    what = order.do
    rating = bool(scene.pending and scene.pending["kind"] == "rate")
    if what in MUSIC:
        return Outcome({"do": "music", "change": MUSIC[what]})
    if what == "rate" and rating and order.effort:
        return Outcome({"do": "rate", "effort": order.effort})
    if what in ("yes", "no") and rating:
        return Outcome({"do": "none"}, (Line("finish"),))
    if what in ("yes", "no") and not scene.pending:
        return Outcome({"do": "none"})
    if what == "yes":
        return confirm(connection, player, workout_id, scene, now)
    if what == "no":
        remember(connection, workout_id, pending=None)
        line = "swap_no" if scene.pending["kind"] == "swap" else "dropped"
        return Outcome({"do": "dropped"}, (Line(line),))
    if what == "log":
        return ask_to_log(connection, player, workout_id, scene, order, now)
    if what == "busy":
        return around(connection, player, workout_id, scene, order, now)
    if what == "undo":
        if scene.last is None:
            return Outcome({"do": "none"}, (Line("nothing_saved"),))
        remember(connection, workout_id, pending={"kind": "undo", "at": now.isoformat()})
        name = scene.last["exercise"]
        return Outcome({"do": "ask", "kind": "undo"}, (Line("undo_ask", {"exercise": name}),))
    if what in ("next", "skip"):
        following = scene.following
        if following is None:
            return Outcome({"do": "none"}, (Line("no_next"),))
        action = {"do": "open", "exercise": following["name"]} if what == "skip" else {"do": "none"}
        return Outcome(action, (announce(following),))
    if what == "remaining":
        left = sum(1 for exercise in scene.exercises if scene.left(exercise))
        values = {"exercises": left, "sets": scene.sets_left}
        return Outcome({"do": "none"}, (Line("remaining", values),))
    if what == "repeat":
        return Outcome({"do": "how", "exercise": scene.named(order.exercise)["name"]})
    if what == "rest":
        rest = scene.current["rest"]
        return Outcome({"do": "rest", "seconds": rest}, (Line("rest", {"rest": rest}),))
    if what == "stop_rest":
        return Outcome({"do": "stop_rest"}, (Line("rest_over"),))
    if what == "xp":
        return Outcome({"do": "none"}, (worth(connection, player, scene),))
    if what == "finish":
        if scene.last is None:
            return Outcome({"do": "none"}, (Line("nothing_saved"),))
        remember(connection, workout_id, pending={"kind": "rate", "at": now.isoformat()})
        return Outcome({"do": "finish"}, (Line("finish"),))
    return Outcome({"do": "none"})


def around(
    connection: Connection, player, workout_id, scene: Scene, order: Order, now: datetime
) -> Outcome:
    """Somebody else is on the equipment: something fair instead, or this one later."""
    current = scene.current
    stations = gym.BY_NAME[current["name"]].stations
    if not stations:
        return Outcome({"do": "none"}, (Line("no_swap"),))
    station = order.equipment if order.equipment in stations else stations[0]
    training.mark_busy(connection, player, station, True, now)
    following = scene.following
    if not scene.done.get(current["name"]):
        taken = {exercise["name"] for exercise in scene.exercises}
        others = training.swaps(connection, player, current["name"], now)
        if other := next((o["name"] for o in others if o["name"] not in taken), None):
            pending = {"kind": "swap", "exercise": current["name"], "to": other}
            remember(connection, workout_id, pending={**pending, "at": now.isoformat()})
            return Outcome({"do": "ask", **pending}, (Line("swap_ask", {"name": other}),))
    if following is None:
        return Outcome({"do": "none"}, (Line("no_swap"),))
    action = {"do": "open", "exercise": following["name"]}
    return Outcome(action, (Line("do_later"), announce(following)))


def announce(exercise: dict) -> Line:
    values = {name: exercise[name] for name in ("name", "sets", "low", "high")}
    if exercise.get("weight"):
        return Line("next_weighted", values | {"weight": f"{exercise['weight']:g}"})
    held = gym.BY_NAME[exercise["name"]].held
    return Line("next_held" if held else "next", values)


def worth(connection: Connection, player, scene: Scene) -> Line:
    paid = connection.execute(
        "select 1 from workouts where player_id = %s and for_date = %s and xp > 0",
        [player.id, player.today()],
    ).fetchone()
    if paid:
        return Line("xp_paid")
    planned = sum(exercise["sets"] for exercise in scene.exercises)
    expected = gym.minutes(scene.exercises) * 60
    share = (planned - scene.sets_left) / planned
    return Line("xp", {"xp": progression.mission_xp(round(expected * share), expected)})


def ask_to_log(
    connection: Connection, player, workout_id, scene: Scene, order: Order, now: datetime
) -> Outcome:
    """Puts together what was said now and a moment ago, then asks for a yes."""
    before = scene.pending if scene.pending and scene.pending["kind"] == "log" else None
    if before and order.exercise not in (None, before["exercise"]):
        before = None
    exercise = scene.named(order.exercise or (before and before["exercise"]))
    lift = gym.BY_NAME[exercise["name"]]
    number = scene.done.get(lift.name, 0) + 1
    if number > MOST_SETS:
        return Outcome({"do": "none"}, (Line("too_many"),))
    reps = order.reps or (before and before["reps"])
    weight = order.weight if order.weight is not None else before and before["weight"]
    if not lift.step:
        weight = 0
    elif weight is None and reps:
        # They often say only the repetitions. Then it is the weight of the set before.
        same = scene.last and scene.last["exercise"] == lift.name
        weight = float(scene.last["weight_kg"]) if same else exercise["weight"]
    pending = {
        "kind": "log",
        "exercise": lift.name,
        "reps": reps,
        "weight": weight,
        "at": now.isoformat(),
    }
    remember(connection, workout_id, pending=pending)
    shown = {name: pending[name] for name in ("kind", "exercise", "reps", "weight")}
    action = {"do": "ask", **shown, "number": number, "held": lift.held}
    if not reps:
        return Outcome(action, (Line("how_long" if lift.held else "how_many"),))
    values = {"set": number, "reps": reps, "weight": f"{weight:g}", "exercise": lift.name}
    key = "log_held" if lift.held else "log_weighted" if weight else "log"
    return Outcome(action, (Line(key, values),))


def confirm(connection: Connection, player, workout_id, scene: Scene, now: datetime) -> Outcome:
    pending = scene.pending
    if pending["kind"] == "undo":
        remember(connection, workout_id, pending=None)
        if scene.last:
            last = scene.last
            training.drop_set(connection, player, workout_id, last["exercise"], last["number"])
        return Outcome({"do": "undone"}, (Line("undone"),))
    if pending["kind"] == "swap":
        remember(connection, workout_id, pending=None)
        new = training.swap(connection, player, workout_id, pending["exercise"], pending["to"])
        if new is None:
            return Outcome({"do": "none"})
        return Outcome({"do": "swapped", "exercise": new["name"]}, (announce(new),))
    exercise = scene.named(pending["exercise"])
    name = exercise["name"]
    if pending["reps"] is None:
        held = gym.BY_NAME[name].held
        action = {"do": "ask", "kind": "log", "exercise": name, "reps": None, "weight": None}
        return Outcome(action, (Line("how_long" if held else "how_many"),))
    remember(connection, workout_id, pending=None)
    taken = {
        row["number"]
        for row in connection.execute(
            "select number from workout_sets where workout_id = %s and exercise = %s",
            [workout_id, name],
        )
    }
    number = next(n for n in range(1, MOST_SETS + 2) if n not in taken)
    if number > MOST_SETS:
        return Outcome({"do": "none"}, (Line("too_many"),))
    done = training.LoggedSet(reps=pending["reps"], weight=pending["weight"])
    if not training.log_set(connection, player, workout_id, name, number, done, now):
        return Outcome({"do": "none"})
    return after_a_set(scene, exercise)


def after_a_set(before: Scene, exercise: dict) -> Outcome:
    """What comes now that one more set is in the log, with a word at the milestones."""
    counted = before.done | {exercise["name"]: before.done.get(exercise["name"], 0) + 1}
    now = Scene(before.exercises, counted, exercise, None, (), None)
    planned = sum(one["sets"] for one in now.exercises)
    half = before.sets_left * 2 > planned >= now.sets_left * 2
    cheer = (Line("halfway"),) if half and now.sets_left else ()
    saved = {"do": "saved", "exercise": exercise["name"]}
    if not now.sets_left:
        return Outcome(saved, (Line("saved_all"),))
    rest = exercise["rest"]
    if left := now.left(exercise):
        values = {"left": left, "rest": rest}
        return Outcome({**saved, "seconds": rest}, (Line("saved", values), *cheer))
    following = now.following
    action = {**saved, "open": following["name"], "seconds": rest}
    return Outcome(action, (Line("saved_last"), *cheer, announce(following)))


def facts(scene: Scene, how: dict[str, str]) -> str:
    """What the mentor may say about the workout when somebody just talks to them."""
    current = scene.current
    done = scene.done.get(current["name"], 0)
    lines = [
        f"They are in the middle of a gym workout, at {current['name']}. Sets of it done: {done}. "
        f"Sets of it left: {scene.left(current)}, of {current['low']} to {current['high']} "
        f"{'seconds' if gym.BY_NAME[current['name']].held else 'repetitions'}.",
        f"How it is done: {how[current['name']]}",
        f"Rest between sets: {current['rest']} seconds.",
        f"Sets left in the whole workout: {scene.sets_left}.",
    ]
    if current.get("weight"):
        lines.append(f"Planned weight: {current['weight']:g} kilos.")
    if scene.following:
        lines.append(f"After it comes {scene.following['name']}.")
    return " ".join(lines)


def spoken(outcome: Outcome, player, language: str) -> str:
    """The fixed words for an outcome, in one language."""
    said = []
    for line in outcome.lines:
        if line.key == "halfway":
            said.append(coach.scripts()[language].mentors[player.universe]["halfway"])
        else:
            said.append(line.said(language))
    if outcome.action["do"] == "how":
        said.append(coach.words(coach.key(outcome.action["exercise"]), player.universe, language))
    return " ".join(said)


def take_turn(connection: Connection, player, day, per_player: int, everyone: int) -> bool:
    """Counts one spoken order. False when today's are used up."""
    total = connection.execute(
        "select coalesce(sum(turns), 0) as turns from live_turns where day = %s", [day]
    ).fetchone()["turns"]
    if total >= everyone:
        return False
    row = connection.execute(
        """
        insert into live_turns values (%s, %s, 1)
        on conflict (player_id, day) do update set turns = live_turns.turns + 1
        where live_turns.turns < %s
        returning turns
        """,
        [player.id, day, per_player],
    ).fetchone()
    return row is not None
