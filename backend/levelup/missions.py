"""Builds a workout from a reviewed list with fixed rules. No model is involved."""

from dataclasses import asdict, dataclass
from datetime import date
from typing import Annotated, Literal, get_args

from pydantic import Field

Goal = Literal["strength", "stamina", "flexibility", "habit"]
Level = Literal["beginner", "regular", "advanced"]
Area = Literal["knee", "ankle", "back", "shoulder", "wrist", "jump"]
Weekday = Annotated[int, Field(ge=0, le=6)]
"""Monday is 0."""
FEWEST_TRAINING_DAYS = 2
"""Sore places to leave out, and "jump" for anyone who has to keep the floor quiet."""
Category = Literal["strength", "stamina", "mobility"]
Place = Literal["floor", "chair", "wall", "feet"]
Twist = Literal["no_time", "weather", "no_equipment", "no_space"]
"""The excuses that change today's mission so that they stop being true."""
TWISTS = get_args(Twist)
SHORT_ROUNDS = 3
FEWEST_MOVES = 3
SHORT_MINUTES = 4

SESSION_MINUTES = (10, 15, 20, 30)
LEVEL_ORDER = ("beginner", "regular", "advanced")
ROUND_SECONDS = 60
WEEK: dict[str, tuple[Category, ...]] = {
    # Indexed by weekday, Monday first. Hard categories never fall on consecutive days.
    "strength": (
        "strength", "mobility", "strength", "stamina", "strength", "mobility", "mobility"
    ),
    "stamina": (
        "stamina", "mobility", "stamina", "strength", "stamina", "mobility", "mobility"
    ),
    "flexibility": (
        "mobility", "strength", "mobility", "stamina", "mobility", "mobility", "mobility"
    ),
    "habit": (
        "stamina", "mobility", "strength", "mobility", "stamina", "mobility", "mobility"
    ),
}  # fmt: skip


@dataclass(frozen=True)
class Rung:
    """How hard a mission is. The seconds of a round always add up to a minute."""

    level: Level
    """The hardest exercises it may use."""
    work: int
    rest: int


LADDER = (
    Rung("beginner", 20, 40),
    Rung("beginner", 25, 35),
    Rung("beginner", 30, 30),
    Rung("beginner", 35, 25),
    Rung("regular", 40, 20),
    Rung("advanced", 45, 15),
    Rung("advanced", 50, 10),
)
USUAL: dict[Level, int] = {"beginner": 2, "regular": 4, "advanced": 5}
"""Where each level starts. The ratings after a mission move the next one from there."""
STRETCH_LADDER = tuple(Rung("beginner", work, 60 - work) for work in (30, 35, 40, 45, 50))
USUAL_STRETCH = 3


@dataclass(frozen=True)
class Exercise:
    name: str
    how: str
    category: Category
    level: Level = "beginner"
    loads: tuple[Area, ...] = ()
    """Body areas this puts weight or strain on, and whether it involves jumping."""
    place: Place = "floor"


EXERCISES = [
    Exercise("Wall push-ups", "Hands on a wall, body straight. Bend your elbows and press back.",
             "strength", loads=("shoulder", "wrist"), place="wall"),
    Exercise("Glute bridges", "Lie on your back, knees bent. Lift your hips, pause, lower slowly.",
             "strength"),
    Exercise("Chair squats", "Sit back until you touch a chair, then stand up tall.",
             "strength", loads=("knee",), place="chair"),
    Exercise("Heel slides", "Lie on your back. Slide one heel away along the floor and return.",
             "strength"),
    Exercise("Side-lying leg lifts", "Lie on one side. Lift the top leg a little and lower it.",
             "strength"),
    Exercise("Push-ups", "Hands under shoulders. Lower with control. Drop to your knees any time.",
             "strength", "regular", ("shoulder", "wrist")),
    Exercise("Squats", "Feet shoulder-width apart. Sit back and down, chest up, then stand.",
             "strength", "regular", ("knee",), place="feet"),
    Exercise("Forearm plank", "Rest on your forearms, body in one line. Keep breathing.",
             "strength", "regular", ("shoulder", "back")),
    Exercise("Single-leg bridges", "A glute bridge with one foot lifted. Swap legs halfway.",
             "strength", "advanced", ("back",)),
    Exercise("Reverse lunges", "Step back and lower gently, then return. Swap legs each time.",
             "strength", "advanced", ("knee", "ankle"), place="feet"),
    Exercise("Seated punches", "Sit tall on a chair. Punch forward with loose, quick arms.",
             "stamina", place="chair"),
    Exercise("Seated arm circles", "Sit tall. Draw big circles with both arms. Reverse halfway.",
             "stamina", loads=("shoulder",), place="chair"),
    Exercise("Seated marches", "Sit tall. Lift one knee, then the other, at a steady beat.",
             "stamina", place="chair"),
    Exercise("Seated side reaches", "Sit tall. Reach across with one arm, then the other, briskly.",
             "stamina", place="chair"),
    Exercise("March on the spot", "Lift your knees and swing your arms.",
             "stamina", loads=("knee", "ankle"), place="feet"),
    Exercise("Side steps", "Step side to side with soft knees and swinging arms.",
             "stamina", loads=("knee", "ankle"), place="feet"),
    Exercise("Jumping jacks", "Jump feet out as arms go up. Step instead of jumping if you prefer.",
             "stamina", "regular", ("knee", "ankle", "shoulder", "jump"), place="feet"),
    Exercise("High knees", "Jog on the spot, bringing your knees up.",
             "stamina", "regular", ("knee", "ankle", "jump"), place="feet"),
    Exercise("Fast feet", "Quick, tiny steps on the spot. Stay light.",
             "stamina", "advanced", ("knee", "ankle", "jump"), place="feet"),
    Exercise("Seated side bends", "Sit tall. Reach one arm over and lean gently. Swap sides.",
             "mobility", place="chair"),
    Exercise("Chest opener", "Clasp your hands behind you, or hold a towel, and open your chest.",
             "mobility", loads=("shoulder",)),
    Exercise("Lying leg stretch", "Lie down. Hold behind one thigh and straighten that leg gently.",
             "mobility"),
    Exercise("Seated twists", "Sit tall. Turn slowly to one side, breathe out, then swap.",
             "mobility", loads=("back",), place="chair"),
    Exercise("Calf stretch", "Hands on a wall, one leg back, heel down. Swap legs halfway.",
             "mobility", loads=("ankle",), place="wall"),
    Exercise("Lying hip stretch", "Lie down. Rest one ankle on the other knee. Swap halfway.",
             "mobility", loads=("knee",)),
    Exercise("Slow belly breathing", "Lie or sit. Breathe in for four counts and out for six.",
             "mobility"),
]  # fmt: skip

WARM_UP = [
    Exercise("Shoulder rolls", "Roll your shoulders slowly back, then forward.", "mobility"),
    Exercise("Easy breathing", "Stand or sit tall. Breathe in slowly and out slowly.", "mobility"),
]
COOL_DOWN = [
    Exercise("Gentle side reach", "Reach one arm up and over, then the other. Easy.", "mobility"),
    Exercise("Slow it down", "Sit down, relax your hands and let your breath settle.", "mobility"),
]
EASY_SECONDS = 30


@dataclass(frozen=True)
class Step:
    name: str
    how: str
    part: Literal["warm-up", "main", "cool-down"]
    seconds: int
    rest: int
    block: str
    """The group of rounds this belongs to."""


def category_for(goal: Goal, day: date) -> Category:
    return WEEK[goal][day.weekday()]


def suitable(category: Category, level: Level, limits: set[Area]) -> list[Exercise]:
    allowed = LEVEL_ORDER[: LEVEL_ORDER.index(level) + 1]
    found = [
        exercise
        for exercise in EXERCISES
        if exercise.category == category
        and exercise.level in allowed
        and not limits.intersection(exercise.loads)
    ]
    # Harder options first, so a regular does not get a beginner's mission.
    return sorted(found, key=lambda exercise: -LEVEL_ORDER.index(exercise.level))


def main_step(exercise: Exercise, rung: Rung, block: str) -> Step:
    return Step(exercise.name, exercise.how, "main", rung.work, rung.rest, block)


def slots(minutes: int) -> int:
    """How many one-minute rounds fit between the warm-up and the cool-down."""
    easy = len(WARM_UP) + len(COOL_DOWN)
    return (minutes * 60 - easy * EASY_SECONDS) // ROUND_SECONDS


def wrap(main: list[Step]) -> list[Step]:
    return [
        *(Step(e.name, e.how, "warm-up", EASY_SECONDS, 0, "warm-up") for e in WARM_UP),
        *main,
        *(Step(e.name, e.how, "cool-down", EASY_SECONDS, 0, "cool-down") for e in COOL_DOWN),
    ]


def build_plan(
    goal: Goal, rung: Rung, minutes: int, limits: set[Area], day: date
) -> tuple[Category, list[Step]]:
    category = category_for(goal, day)
    choices = suitable(category, rung.level, limits)
    circuit = choices[: min(5, len(choices))]
    turn = day.toordinal() % len(circuit)
    circuit = circuit[turn:] + circuit[:turn]
    rounds = range(slots(minutes))
    return category, wrap([main_step(circuit[i % len(circuit)], rung, category) for i in rounds])


def reshape(plan: list[dict], twist: Twist, level: Level, limits: set[Area]) -> list[dict]:
    """The same mission with one excuse taken away. Every mission is already done indoors."""
    if twist == "no_time":
        return shorten(plan)
    if twist == "no_equipment":
        return swap(plan, ("chair", "wall"), level, limits)
    if twist == "no_space":
        return swap(plan, ("floor", "chair"), level, limits)
    return plan


def shorten(plan: list[dict]) -> list[dict]:
    """Four minutes: one warm-up, three rounds from across the mission, one cool-down."""
    parts = {part: [s for s in plan if s["part"] == part] for part in ("warm-up", "cool-down")}
    rounds = list({(s["block"], s["name"]): s for s in plan if s["part"] == "main"}.values())
    picked = [rounds[i * len(rounds) // SHORT_ROUNDS] for i in range(SHORT_ROUNDS)]
    return [*parts["warm-up"][:1], *picked, *parts["cool-down"][-1:]]


def lighten(plan: list[dict]) -> list[dict]:
    """The same mission with half of its main part, for a day when the body needs less."""
    main = [n for n, step in enumerate(plan) if step["part"] == "main"]
    dropped = set(main[max(SHORT_ROUNDS, (len(main) + 1) // 2) :])
    return [step for n, step in enumerate(plan) if n not in dropped]


def swap(plan: list[dict], places: tuple[Place, ...], level: Level, limits: set[Area]) -> list:
    """Trade the exercises that need another place for ones of the same kind that don't."""
    known = {exercise.name: exercise for exercise in EXERCISES}
    turn, changed = 0, []
    for step in plan:
        exercise = known.get(step["name"])
        if step["part"] == "main" and exercise and exercise.place not in places:
            found = suitable(exercise.category, level, limits)
            choices = [choice for choice in found if choice.place in places]
            # Two moves over and over is a poor workout. The floor is there in every room.
            spare = [choice for choice in found if choice.place == "floor"]
            choices += [c for c in spare if c not in choices][: max(0, FEWEST_MOVES - len(choices))]
            if choices:
                choice = choices[turn % len(choices)]
                step, turn = {**step, "name": choice.name, "how": choice.how}, turn + 1
        changed.append(step)
    return changed


def summarise(steps: list[dict]) -> list[dict]:
    """The plan as the dashboard shows it: each exercise once, with how many rounds."""
    summary: dict[tuple[str, str], dict] = {}
    for step in steps:
        entry = summary.setdefault((step["part"], step["name"]), {**step, "rounds": 0})
        entry["rounds"] += 1
    return list(summary.values())


def as_json(steps: list[Step]) -> list[dict]:
    return [asdict(step) for step in steps]
