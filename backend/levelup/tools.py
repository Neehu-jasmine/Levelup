"""What a mentor can look up and do for a player who just talks to them.

Sarvam 105B picks from this list and never touches the database. Code checks every pick against
what was really said and what the player really has, does it, and hands back facts. The mentor may
use those facts and no others.
"""

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Literal, get_args

from psycopg import Connection
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from levelup import achievements, awards, habits, patterns, players, recovery, stats, steps
from levelup import training as gym_log
from levelup.languages import LANGUAGES
from levelup.live import Line, numbers_in
from levelup.missions import SHORT_MINUTES
from levelup.packs import load_packs

Topic = Literal[
    "progress", "workouts", "plan", "habits", "steps", "recovery", "achievements", "patterns"
]
UNDO_LASTS = timedelta(minutes=10)
LAST_WORKOUTS = 5
MOST_CALLS = 3
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")

ROUTER = """You listen to a player of a fitness app and pick the tools that their mentor needs to \
answer them. They speak {language} or any mix of languages, and the words come from speech \
recognition, so expect small mistakes. Rules:
- Call a tool only for what they clearly ask for or clearly say they did. Otherwise call none.
- An excuse, a joke, a feeling, a greeting or a plan for later needs no tool.
- Questions about their own numbers, plan, history or how they are doing need look_up. Pick every \
topic that is needed, and "patterns" when they ask how they are doing, what goes wrong or why they \
keep missing things.
- log_habit is only for something they say is already done, or ask you to mark as done. A question \
about a habit is look_up.
- start_workout is only for wanting to begin right now.
- Use a number only if they said it.
{open}"""


@dataclass
class Found:
    """What came of the picks: facts to speak from, and what the app has to do."""

    facts: list[str] = field(default_factory=list)
    did: list[str] = field(default_factory=list)
    """Changes that were really made, in words."""
    lines: list[Line] = field(default_factory=list)
    """The same in fixed words, in case no model can be reached."""
    praise: bool = False
    """What they did deserves a word of the mentor's own."""
    action: dict | None = None
    offer: patterns.Offer | None = None
    cheer: bool | None = None
    """Set when the tone was changed just now."""
    names: list[str] = field(default_factory=list)
    """Tools that ran, for the player to see."""

    def __bool__(self) -> bool:
        return bool(self.facts or self.did)


class Pick(BaseModel):
    model_config = ConfigDict(extra="ignore")


class LookUp(Pick):
    topics: list[Topic] = Field(min_length=1, max_length=len(get_args(Topic)))


class StartWorkout(Pick):
    which: Literal["mission", "gym"] = "mission"


class LogHabit(Pick):
    habit: str
    amount: int | None = Field(default=None, ge=1, le=100)
    whole_day: bool = False


class ChangeTone(Pick):
    tone: Literal["roast", "cheer", "surprise"]


class AnswerOffer(Pick):
    yes: bool


PICKS: dict[str, type[Pick]] = {
    "look_up": LookUp,
    "start_workout": StartWorkout,
    "log_habit": LogHabit,
    "shorten_mission": Pick,
    "change_tone": ChangeTone,
    "answer_offer": AnswerOffer,
    "undo": Pick,
}


def tool(name: str, description: str, properties: dict | None = None, needed=()) -> dict:
    parameters = {"type": "object", "properties": properties or {}, "required": list(needed)}
    return {
        "type": "function",
        "function": {"name": name, "description": description, "parameters": parameters},
    }


class Toolbox:
    """The tools for one player at one moment."""

    def __init__(self, player: "players.Player", now: datetime):
        self.player = player
        self.now = now
        self.offer: patterns.Offer | None = None
        self.changed: dict | None = None
        self.mine: list[habits.Habit] = []

    def open(self, connection: Connection) -> "Toolbox":
        self.mission = players.todays_mission(connection, self.player)
        self.mine = habits.this_week(connection, self.player)
        self.offer = patterns.notice(connection, self.player, self.mission)
        row = connection.execute(
            "select habit_id, day, before, made_at from voice_changes where player_id = %s",
            [self.player.id],
        ).fetchone()
        recent = row and self.now - row["made_at"] < UNDO_LASTS
        self.changed = row if recent and row["day"] == self.player.today() else None
        return self

    # For the model that picks

    def orders(self, language: str) -> str:
        waiting = []
        if self.offer:
            waiting.append(
                f"The mentor has just made this offer: {self.offer.facts} Call answer_offer only "
                "if they clearly say yes or no to it."
            )
        if self.changed:
            waiting.append(
                "The app has just marked a habit for them. Call undo if they say that was wrong."
            )
        return ROUTER.format(
            language=f"{language} ({LANGUAGES[language].code})", open="\n".join(waiting)
        )

    def tools(self) -> list[dict]:
        kinds = dict.fromkeys(habit.category for habit in self.mine if habit.category != "custom")
        found = [
            tool(
                "look_up",
                "Read the player's real data. progress: XP, level, rank, streak, score. workouts: "
                "what they trained and lifted. plan: today's mission, the next gym workout, goal "
                "and training days. habits, steps: today and the last weeks. recovery: how hard "
                "to go today. achievements: cards and badges, and the next ones. patterns: what "
                "keeps going wrong or right.",
                {"topics": {"type": "array", "items": {"enum": list(get_args(Topic))}}},
                ["topics"],
            ),
            tool(
                "start_workout",
                "Open and start a workout now. mission is today's short mission at home, gym is "
                "the gym plan.",
                {"which": {"enum": ["mission", "gym"]}},
                ["which"],
            ),
            tool(
                "change_tone",
                "Change how the mentor talks from now on: roast, cheer (no teasing) or surprise "
                "(a mix). Only when they ask for it.",
                {"tone": {"enum": ["roast", "cheer", "surprise"]}},
                ["tone"],
            ),
        ]
        if self.mine:
            found.append(
                tool(
                    "log_habit",
                    "Mark a habit as done today. 'other' is one that isn't in the list. amount is "
                    "how many glasses, minutes or times they said, and whole_day is true if that "
                    "is all of today together.",
                    {
                        "habit": {"enum": [*kinds, "other"]},
                        "amount": {"type": "integer"},
                        "whole_day": {"type": "boolean"},
                    },
                    ["habit"],
                )
            )
        if self.can_shorten:
            found.append(tool("shorten_mission", "Make today's mission short. Only if they ask."))
        if self.offer:
            found.append(
                tool(
                    "answer_offer",
                    "Their yes or no to the mentor's offer.",
                    {"yes": {"type": "boolean"}},
                    ["yes"],
                )
            )
        if self.changed:
            found.append(tool("undo", "Take back the habit that was just marked."))
        return found

    @property
    def can_shorten(self) -> bool:
        return not self.mission["completed"] and self.mission["minutes"] > SHORT_MINUTES

    # Carrying it out

    def run(self, connection: Connection, picks: list[tuple[str, str]], said: str) -> Found:
        """Only what is on the list, with the arguments it allows. Anything else is left out."""
        found = Found()
        allowed = {one["function"]["name"] for one in self.tools()}
        do: dict[str, Callable] = {
            "look_up": self.look_up,
            "start_workout": self.start_workout,
            "log_habit": self.log_habit,
            "shorten_mission": self.shorten,
            "change_tone": self.change_tone,
            "answer_offer": self.answer_offer,
            "undo": self.undo,
        }
        for name, arguments in dict.fromkeys(picks[:MOST_CALLS]):
            if name not in allowed:
                continue
            try:
                pick = PICKS[name].model_validate(json.loads(arguments or "{}"))
            except (ValueError, ValidationError):
                continue
            do[name](connection, pick, said, found)
            found.names.append(name)
        return found

    def start_workout(self, connection: Connection, pick: StartWorkout, said: str, found: Found):
        if patterns.resting(connection, self.player, self.player.today()):
            found.facts.append("They are resting today, so no workout was started. Rest is right.")
            return
        plan = gym_log.brief(connection, self.player)
        # Without a gym plan, "my workout" can only be today's mission, as long as that is open.
        gym = self.mission["completed"] or (pick.which == "gym" and plan is not None)
        if gym and plan is None:
            found.facts.append(
                "Today's mission is finished already, and the next one comes tomorrow. They have "
                "no gym plan yet. The Gym page asks a few questions and makes one."
            )
            found.action = {"do": "open", "tab": "gym", "start": False}
        elif gym and plan["done_today"]:
            found.facts.append(f"They finished today's gym workout already: {plan['done_today']}.")
        elif gym:
            name = plan["under_way"] or plan["name"]
            found.did.append(f"opened the gym workout {name} for them, and it starts now")
            found.lines.append(Line("starting"))
            found.action = {"do": "open", "tab": "gym", "start": True}
        else:
            found.did.append(
                f"opened today's mission for them, {self.mission['title']}, "
                f"{self.mission['minutes']} minutes, and it starts now"
            )
            found.lines.append(Line("starting"))
            found.action = {"do": "open", "tab": "train", "start": True}

    def log_habit(self, connection: Connection, pick: LogHabit, said: str, found: Found):
        today = self.player.today()
        habit = self.meant(pick.habit, said)
        if habit is None:
            found.facts.append(
                "No habit was marked, because it isn't clear which one they mean. They can say its "
                "name again, or tick it on the Habits page."
            )
            return
        label, before = patterns.called(habit), habit.amounts.get(today, 0)
        if habit.kind.counted:
            found.facts.append(
                f"Nothing was marked: {label} ticks itself from what they really do. Today it is "
                f"{'done' if habit.done_on(today) else 'not done yet'}."
            )
            return
        target = habit.plan_on(today).target
        amount, numbers = target, numbers_in(said)
        # Without a number they did what was planned. The model may still fill one in.
        if pick.amount is not None and numbers:
            if pick.amount not in numbers:
                found.facts.append(f"Nothing was marked: the number for {label} wasn't clear.")
                return
            amount = pick.amount + (0 if pick.whole_day else before)
        amount = min(amount, 100)
        if amount <= before:
            found.facts.append(
                f"Nothing had to be changed: {label} is marked already, {before} of {target} "
                f"{habit.kind.unit} today."
            )
            return
        habits.tick(
            connection, self.player, habit.id, habits.Tick(day=today, amount=amount), self.now
        )
        connection.execute(
            "insert into voice_changes values (%s, %s, %s, %s, %s) on conflict (player_id) do "
            "update set habit_id = excluded.habit_id, day = excluded.day, "
            "before = excluded.before, made_at = excluded.made_at",
            [self.player.id, habit.id, today, before, self.now],
        )
        habit.amounts[today] = amount
        week = habit.week(today)
        state = "done for today" if amount >= target else f"{target - amount} still to go today"
        found.did.append(
            f"marked {label}: {amount} of {target} {habit.kind.unit} today, {state}. This week "
            f"they kept it on {week.done} of {week.need} days. Be glad about it and never tease"
        )
        found.lines.append(Line("habit_saved"))
        found.praise = True
        found.action = {"do": "refresh", "undo": True}

    def meant(self, kind: str, said: str) -> habits.Habit | None:
        """The habit of that kind. A name of the player's own is matched here and never sent."""
        if known := [habit for habit in self.mine if habit.category == kind != "custom"]:
            # The same kind can be there in the morning and in the evening.
            today = self.player.today()
            return next((habit for habit in known if not habit.done_on(today)), known[0])
        spoken = f" {plain(said)} "
        named = [
            habit
            for habit in self.mine
            if habit.category == "custom" and f" {plain(habit.name)} " in spoken
        ]
        return named[0] if len(named) == 1 else None

    def shorten(self, connection: Connection, pick: Pick, said: str, found: Found):
        players.reshape_mission(connection, self.player, "no_time")
        self.mission = players.todays_mission(connection, self.player)
        found.did.append(f"cut today's mission down to {self.mission['minutes']} minutes")
        found.lines.append(Line("shorter", {"minutes": self.mission["minutes"]}))
        found.action = {"do": "refresh"}

    def change_tone(self, connection: Connection, pick: ChangeTone, said: str, found: Found):
        players.change_motivation(connection, self.player, pick.tone)
        self.player = self.player.model_copy(update={"motivation": pick.tone})
        how = {
            "roast": "you roast their excuses again",
            "cheer": "you cheer them on and never tease",
            "surprise": "they never know if a roast or a cheer comes next",
        }
        found.cheer = pick.tone == "cheer"
        found.did.append(f"changed how you talk to them: from now on {how[pick.tone]}")
        found.lines.append(Line("tone_changed"))
        found.action = {"do": "refresh"}

    def answer_offer(self, connection: Connection, pick: AnswerOffer, said: str, found: Found):
        offer = self.offer
        patterns.answer(connection, self.player, offer, pick.yes)
        self.offer = None
        found.action = {"do": "refresh"}
        if not pick.yes:
            found.did.append("left everything as it was, as they wished. That is fine")
            found.lines.append(Line("offer_no"))
        elif offer.kind == "mission":
            self.shorten(connection, pick, said, found)
        else:
            habits.change(connection, self.player, offer.habit.id, offer.plan)
            found.did.append(f"made the change they said yes to. It was: {offer.facts}")
            found.lines.append(Line("offer_yes"))

    def undo(self, connection: Connection, pick: Pick, said: str, found: Found):
        change = self.changed
        new = habits.Tick(day=change["day"], amount=change["before"])
        habits.tick(connection, self.player, change["habit_id"], new, self.now)
        connection.execute("delete from voice_changes where player_id = %s", [self.player.id])
        self.changed = None
        found.did.append("took back the habit that was just marked. It was a mistake, no problem")
        found.lines.append(Line("habit_undone"))
        found.action = {"do": "refresh"}

    # Looking things up

    def look_up(self, connection: Connection, pick: LookUp, said: str, found: Found):
        for topic in dict.fromkeys(pick.topics):
            found.facts += LOOK_UPS[topic](connection, self)
        if "patterns" in pick.topics and self.offer:
            found.offer = self.offer


def plain(words: str) -> str:
    return " ".join(re.sub(r"[^\w\s\u0900-\u0d7f]", " ", words.casefold()).split())


def when(day: date, today: date) -> str:
    away = (today - day).days
    return {0: "today", 1: "yesterday"}.get(away, f"{away} days ago")


def progress(connection: Connection, box: Toolbox) -> list[str]:
    player = box.player
    now, score = players.progress(connection, player), players.scoreboard(connection, player)
    record = stats.overview(connection, player, player.joined(), player.today())
    lines = [
        f"They have {now['xp']} XP, are on level {now['level']} and need "
        f"{now['level_to'] - now['xp']} more XP for level {now['level'] + 1}. Rank: {now['rank']}.",
        f"Training streak: {record['streak']} planned days in a row, best ever "
        f"{record['best_streak']}. Finished missions and workouts: {record['missions']}, "
        f"{record['minutes']} minutes in all, {record['weeks'][-1]['minutes']} of them this week.",
        f"Days won: they have {score['you']}, you, their rival, have {score['rival']}. Today "
        f"{'is won' if score['won_today'] else 'is not won yet'}.",
    ]
    if following := now["next_rank"]:
        need = f"The next rank is {following['name']} at {following['xp']} XP"
        if following["steady_weeks"]:
            need += (
                f" and {following['steady_weeks']} steady weeks, and they have "
                f"{now['steady_weeks']} of those"
            )
        lines.append(need + ".")
    return lines


def workouts(connection: Connection, box: Toolbox) -> list[str]:
    player, today = box.player, box.player.today()
    rows = connection.execute(
        "select for_date, category, active_seconds from training where player_id = %s "
        "order by completed_at desc limit %s",
        [player.id, LAST_WORKOUTS],
    ).fetchall()
    if not rows:
        return ["They have not finished a workout yet."]
    told = ", ".join(
        f"{when(row['for_date'], today)} {row['category']} for "
        f"{max(1, round(row['active_seconds'] / 60))} minutes"
        for row in rows
    )
    lines = [f"Their last workouts, newest first: {told}."]
    past = gym_log.sessions(connection, player)
    if past:
        sets = "; ".join(
            f"{name}: " + ", ".join(f"{reps} with {weight:g} kilos" for reps, weight in done)
            for name, done in past[0]["sets"].items()
        )
        lines.append(f"In the last gym workout, {past[0]['name']}, they did {sets}.")
    return lines + gym_log.facts(connection, player)


def plan(connection: Connection, box: Toolbox) -> list[str]:
    player, mission = box.player, box.mission
    names = ", ".join(step["name"] for step in mission["steps"] if step["part"] == "main")
    state = "finished" if mission["completed"] else "not done yet"
    days = ", ".join(WEEKDAYS[day] for day in sorted(player.training_days))
    return [
        f"Today is {WEEKDAYS[player.today().weekday()]}. Their training days: {days}.",
        f"Today's mission is {mission['title']}, {mission['minutes']} minutes, {state}. Its "
        f"exercises are {names}.",
        f"Their goal is to {players.GOALS[player.goal]}.",
        *gym_log.facts(connection, player),
    ]


def habit_facts(connection: Connection, box: Toolbox) -> list[str]:
    today = box.player.today()
    seen = habits.find_all(connection, box.player, today - timedelta(days=27), today)
    if not seen:
        return ["They have no habits yet. They can add some on the Habits page."]
    lines = []
    for habit in seen:
        week, state = habit.week(today), habit.state(today, today)
        kept = sum(habit.done_on(today - timedelta(days=n)) for n in range(28))
        how = {
            "done": "done today",
            "open": "not done yet today",
            "rest": "resting today",
            "free": "not planned today",
        }[state]
        amount = habit.amounts.get(today, 0)
        # The app promises that nobody but the player sees how long they slept.
        if state == "open" and amount and habit.category != "sleep":
            how += f", {amount} of {habit.plan_on(today).target} {habit.kind.unit} so far"
        lines.append(
            f"{patterns.called(habit).capitalize()}: {how}. This week {week.done} of {week.need} "
            f"days, and {kept} days in the last 28."
        )
    return lines


def step_facts(connection: Connection, box: Toolbox) -> list[str]:
    player, today = box.player, box.player.today()
    week = steps.days(connection, player, today - timedelta(days=6), today)
    now = week[-1]
    if not now.goal and not any(day.count for day in week):
        return ["They have not set up step counting yet. The Steps page does that."]
    line = f"Steps today: {now.count}."
    if now.goal:
        line += f" Their goal is {now.goal}. "
        line += "It is reached." if now.met else f"{max(0, now.goal - now.count)} are missing."
    counted = [day.count for day in week[:-1] if day.count]
    if counted:
        line += (
            f" In the six days before, {len(counted)} have steps, on average "
            f"{round(sum(counted) / len(counted))}, and {sum(day.met for day in week[:-1])} "
            "reached the goal."
        )
    return [line]


def recovery_facts(connection: Connection, box: Toolbox) -> list[str]:
    told = recovery.facts(recovery.today(connection, box.player))
    return told or [
        "They have not checked in at the Recovery Lab today, so you don't know how recovered they "
        "are. A check-in takes a few taps."
    ]


def achievement_facts(connection: Connection, box: Toolbox) -> list[str]:
    player, today = box.player, box.player.today()
    book = achievements.collection(connection, player)
    won = [card for card in book["cards"] if card["unlocked"]]
    lines = [f"They have {len(won)} of {len(book['cards'])} achievement cards."]
    if won:
        latest = sorted(won, key=lambda card: card["unlocked"]["on"], reverse=True)[:3]
        told = ", ".join(
            f"{card['title']} ({when(date.fromisoformat(card['unlocked']['on']), today)})"
            for card in latest
        )
        lines.append(f"The newest: {told}.")
    if following := closest(book):
        lines.append(following)
    badges = awards.trophy_room(connection, player.id, load_packs()[player.universe])
    have = [badge["name"] for badge in badges if badge["earned_on"]]
    lines.append(
        f"They have {len(have)} of {len(badges)} badges{': ' if have else ''}"
        + (", ".join(have) + ".")
        if have
        else f"They have no badges yet, out of {len(badges)}."
    )
    return lines


COUNTED = {
    "consistency": "days in a row with something planned done",
    "fitness": "training days",
    "walking": "walking days",
    "hydration": "days with the water habit kept",
    "recovery": "days with a recovery habit kept",
    "quests": "days with every daily quest done",
    "special": "challenges won",
}


def closest(book: dict, line: str | None = None) -> str | None:
    """The next card that takes the fewest steps, in one line of cards or in all of them."""
    waiting = [
        (card["milestone"] - book["counts"][card["line"]], card)
        for card in book["cards"]
        if not card["unlocked"] and line in (None, card["line"])
    ]
    # A streak can be behind a card that was unlocked before. The nearest one still comes first.
    ahead = [one for one in waiting if one[0] > 0]
    if not ahead:
        return None
    left, card = min(ahead, key=lambda one: one[0])
    return (
        f"The next card is {card['title']}, for {card['milestone']} {COUNTED[card['line']]}. "
        f"{left} more to go."
    )


def pattern_facts(connection: Connection, box: Toolbox) -> list[str]:
    player, today = box.player, box.player.today()
    record = stats.overview(connection, player, player.joined(), today)
    lines = []
    if record["streak"] > 1:
        lines.append(f"Going well: {record['streak']} planned training days in a row.")
    missed = patterns.missed_in_a_row(connection, player, today)
    if missed:
        lines.append(f"Planned training days missed in a row before today: {missed}.")
    # Said only to somebody who asked, so it is no reproach. How to say it is in the prompt.
    if box.offer:
        lines.append(box.offer.facts)
    lines += recovery.facts(recovery.today(connection, player))
    return lines or ["Nothing stands out: no missed training days and no habit that keeps failing."]


LOOK_UPS: dict[Topic, Callable[[Connection, Toolbox], list[str]]] = {
    "progress": progress,
    "workouts": workouts,
    "plan": plan,
    "habits": habit_facts,
    "steps": step_facts,
    "recovery": recovery_facts,
    "achievements": achievement_facts,
    "patterns": pattern_facts,
}


def told_count(card: dict) -> str:
    if card["milestone"] == 1:
        return "their very first time on this path"
    return f"{card['milestone']} {COUNTED[card['line']]}"


def card_facts(connection: Connection, player, key: str) -> tuple[str, str] | None:
    """A card that was just unlocked: its title, and the facts with what comes after it."""
    new = achievements.fresh(connection, player.id)
    card = next((one for one in new if one["key"] == key), None)
    if card is None:
        return None
    following = closest(achievements.collection(connection, player), card["line"])
    facts = f"The achievement card is called {card['title']}. It is for {told_count(card)}."
    return card["title"], f"{facts} {following or 'It is the last card of its kind.'}"
