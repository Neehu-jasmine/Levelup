"""The gym exercise list and the rules that turn it into a plan. No model is involved."""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal, get_args

from levelup.missions import Area

Focus = Literal["muscle", "fat_loss", "strength", "endurance", "general"]
Lifted = Literal["never", "some", "years"]
"""How long somebody has trained with weights."""
Place = Literal["gym", "home"]
Kit = Literal["dumbbells", "barbell", "bench", "machines", "bands", "bar"]
"""`machines` includes cables, and `bar` is a pull-up bar."""
Muscle = Literal["chest", "back", "shoulders", "arms", "legs", "glutes", "core"]
SplitName = Literal["full_body", "upper_lower", "push_pull_legs"]
Pattern = Literal[
    "squat", "hinge", "lunge", "glute", "ham", "calf",
    "push", "fly", "press", "raise", "triceps",
    "pull", "row", "rear", "biceps", "core",
]  # fmt: skip
KITS = get_args(Kit)
Station = Literal[
    "dumbbells", "barbell", "rack", "bench", "cables", "lat_pulldown", "chest_press",
    "shoulder_press", "leg_press", "leg_extension", "leg_curl", "bar", "bands",
]  # fmt: skip
"""One piece of equipment that a gym has or not, and that somebody else can be using."""
STATIONS = get_args(Station)
MACHINES: tuple[Station, ...] = (
    "cables", "lat_pulldown", "chest_press", "shoulder_press", "leg_press", "leg_extension",
    "leg_curl",
)  # fmt: skip
STATIONS_OF: dict[Kit, tuple[Station, ...]] = {
    "dumbbells": ("dumbbells",),
    "barbell": ("barbell", "rack"),
    "bench": ("bench",),
    "machines": MACHINES,
    "bands": ("bands",),
    "bar": ("bar",),
}
MUSCLES = get_args(Muscle)
GYM_MINUTES = (30, 45, 60, 75)
ADULT = 18
OLDER = 60


@dataclass(frozen=True)
class Lift:
    name: str
    how: str
    muscle: Muscle
    pattern: Pattern
    kit: tuple[Kit, ...] = ()
    loads: tuple[Area, ...] = ()
    """Body areas this strains, as in missions.py."""
    start: float = 0
    """A light first weight in kilograms, for each dumbbell where there are two. 0 is no weight."""
    step: float = 0
    """How much to add once every set reaches the top of its range."""
    hard: bool = False
    """Not for somebody who has never lifted."""
    held: bool = False
    """Counted in seconds instead of repetitions."""

    @property
    def stations(self) -> tuple[Station, ...]:
        """What has to be there and free. The piece people queue for comes first."""
        if self.name in STATION_FOR:
            return STATION_FOR[self.name]
        return tuple(sorted(self.kit, key=lambda kit: kit != "bench"))


STATION_FOR: dict[str, tuple[Station, ...]] = {
    "Barbell squats": ("rack", "barbell"),
    "Overhead press": ("rack", "barbell"),
    "Leg press": ("leg_press",),
    "Leg extensions": ("leg_extension",),
    "Leg curls": ("leg_curl",),
    "Machine chest press": ("chest_press",),
    "Machine shoulder press": ("shoulder_press",),
    "Lat pulldowns": ("lat_pulldown",),
    "Cable flys": ("cables",),
    "Triceps pushdowns": ("cables",),
    "Seated cable rows": ("cables",),
    "Face pulls": ("cables",),
    "Cable curls": ("cables",),
}


BIG = {"squat", "hinge", "lunge", "push", "press", "pull", "row", "glute"}

# Within a movement, the first that fits a player is the one they get.
LIFTS = [
    Lift("Goblet squats", "Hold one dumbbell at your chest. Sit down between your knees, then stand.",
         "legs", "squat", ("dumbbells",), ("knee",), 8, 2),
    Lift("Barbell squats", "Bar on your upper back, feet shoulder-width. Sit down and back, then drive up.",
         "legs", "squat", ("barbell",), ("knee", "back"), 20, 5, hard=True),
    Lift("Leg press", "Feet flat on the plate. Bend your knees slowly, then push without locking them.",
         "legs", "squat", ("machines",), ("knee",), 40, 5),
    Lift("Band squats", "Stand on the band and hold it at your shoulders. Sit back, then stand tall.",
         "legs", "squat", ("bands",), ("knee",)),
    Lift("Squats", "Feet shoulder-width apart. Sit back and down, chest up, then stand.",
         "legs", "squat", (), ("knee",)),
    Lift("Leg extensions", "Sit back in the machine. Straighten your knees, pause, then lower slowly.",
         "legs", "squat", ("machines",), ("knee",), 15, 2.5),
    Lift("Romanian deadlifts", "Dumbbells at your thighs. Push your hips back with a flat back, then stand.",
         "glutes", "hinge", ("dumbbells",), ("back",), 8, 2),
    Lift("Barbell deadlifts", "Bar over your feet. Flat back, brace, and stand up by pushing the floor away.",
         "glutes", "hinge", ("barbell",), ("back",), 30, 5, hard=True),
    Lift("Glute bridges", "Lie on your back, knees bent. Lift your hips, pause, lower slowly.",
         "glutes", "hinge"),
    Lift("Walking lunges", "Dumbbells at your sides. Step forward, lower gently, then step through.",
         "legs", "lunge", ("dumbbells",), ("knee", "ankle"), 5, 1),
    Lift("Reverse lunges", "Step back and lower gently, then return. Swap legs each time.",
         "legs", "lunge", (), ("knee", "ankle")),
    Lift("Hip thrusts", "Upper back on a bench, dumbbell on your hips. Lift your hips and squeeze.",
         "glutes", "glute", ("dumbbells", "bench"), (), 12, 2),
    Lift("Band side walks", "Band around your thighs, knees soft. Take slow steps to one side, then back.",
         "glutes", "glute", ("bands",), ()),
    Lift("Single-leg bridges", "A glute bridge with one foot lifted. Swap legs halfway.",
         "glutes", "glute", (), ("back",)),
    Lift("Leg curls", "Lie on the machine. Bend your knees to bring the pad in, then lower slowly.",
         "legs", "ham", ("machines",), (), 15, 2.5),
    Lift("Heel slides", "Lie on your back. Slide one heel away along the floor and return.",
         "legs", "ham"),
    Lift("Standing calf raises", "Rise onto your toes, pause at the top, then lower all the way.",
         "legs", "calf", (), ("ankle",)),
    Lift("Dumbbell bench press", "Lie on the bench. Lower the dumbbells beside your chest, then press up.",
         "chest", "push", ("dumbbells", "bench"), ("shoulder", "wrist"), 6, 2),
    Lift("Barbell bench press", "Feet flat, shoulders back. Lower the bar to your chest, then press. Ask for a spotter.",
         "chest", "push", ("barbell", "bench"), ("shoulder", "wrist"), 20, 2.5, hard=True),
    Lift("Machine chest press", "Handles at chest height. Press forward, pause, then return slowly.",
         "chest", "push", ("machines",), ("shoulder",), 15, 2.5),
    Lift("Push-ups", "Hands under shoulders. Lower with control. Drop to your knees any time.",
         "chest", "push", (), ("shoulder", "wrist")),
    Lift("Dumbbell floor press", "Lie on the floor. Lower your elbows until they touch it, then press up.",
         "chest", "fly", ("dumbbells",), ("wrist",), 6, 2),
    Lift("Cable flys", "Arms wide with soft elbows. Bring your hands together in front of your chest.",
         "chest", "fly", ("machines",), ("shoulder",), 5, 2.5),
    Lift("Wall push-ups", "Hands on a wall, body straight. Bend your elbows and press back.",
         "chest", "fly", (), ("shoulder", "wrist")),
    Lift("Dumbbell shoulder press", "Dumbbells at your shoulders. Press up without arching your back, then lower.",
         "shoulders", "press", ("dumbbells",), ("shoulder", "wrist"), 5, 1),
    Lift("Overhead press", "Bar at your collarbones, squeeze your glutes. Press it overhead, then lower slowly.",
         "shoulders", "press", ("barbell",), ("shoulder", "wrist", "back"), 20, 2.5, hard=True),
    Lift("Machine shoulder press", "Back against the pad. Press the handles up, then lower slowly.",
         "shoulders", "press", ("machines",), ("shoulder",), 10, 2.5),
    Lift("Band shoulder press", "Stand on the band. Press your hands from your shoulders to overhead.",
         "shoulders", "press", ("bands",), ("shoulder",)),
    Lift("Lateral raises", "Dumbbells at your sides. Lift them out to shoulder height with soft elbows.",
         "shoulders", "raise", ("dumbbells",), ("shoulder",), 3, 1),
    Lift("Band pull-aparts", "Hold the band in front of you. Pull it apart until it touches your chest.",
         "shoulders", "raise", ("bands",), ()),
    Lift("Triceps pushdowns", "Elbows by your sides. Push the cable down until your arms are straight.",
         "arms", "triceps", ("machines",), ("wrist",), 10, 2.5),
    Lift("Overhead triceps extensions", "One dumbbell overhead in both hands. Lower it behind you, then straighten.",
         "arms", "triceps", ("dumbbells",), ("shoulder", "wrist"), 6, 1),
    Lift("Bench dips", "Hands on a sturdy bench behind you. Lower a little, then press up.",
         "arms", "triceps", ("bench",), ("shoulder", "wrist")),
    Lift("Lat pulldowns", "Hands wide on the bar. Pull it to your upper chest, then let it rise slowly.",
         "back", "pull", ("machines",), ("shoulder",), 20, 2.5),
    Lift("Pull-ups", "Hang from the bar. Pull your chest towards it, then lower all the way.",
         "back", "pull", ("bar",), ("shoulder", "wrist"), hard=True),
    Lift("Band pulldowns", "Hold the band overhead, hands wide. Pull it down to your chest slowly.",
         "back", "pull", ("bands",), ()),
    Lift("One-arm dumbbell rows", "One hand on a support, back flat. Pull the dumbbell to your hip.",
         "back", "row", ("dumbbells",), (), 8, 2),
    Lift("Barbell rows", "Hips back, back flat. Pull the bar to your stomach, then lower it slowly.",
         "back", "row", ("barbell",), ("back",), 20, 2.5, hard=True),
    Lift("Seated cable rows", "Sit tall. Pull the handle to your stomach and squeeze your shoulder blades.",
         "back", "row", ("machines",), (), 20, 2.5),
    Lift("Band rows", "Loop the band round your feet, sit tall. Pull your hands to your ribs.",
         "back", "row", ("bands",), ()),
    Lift("Back extensions", "Lie face down, hands by your ears. Lift your chest a little, pause, lower.",
         "back", "row", (), ("back",)),
    Lift("Face pulls", "Cable at face height. Pull the rope to your forehead, elbows high.",
         "shoulders", "rear", ("machines",), ("shoulder",), 7.5, 2.5),
    Lift("Reverse flys", "Lean forward with a flat back. Lift the dumbbells out wide, then lower.",
         "shoulders", "rear", ("dumbbells",), ("shoulder", "back"), 3, 1),
    Lift("Dumbbell curls", "Elbows by your sides. Curl the dumbbells up, then lower them slowly.",
         "arms", "biceps", ("dumbbells",), ("wrist",), 5, 1),
    Lift("Cable curls", "Stand tall, elbows still. Curl the bar up, then lower it slowly.",
         "arms", "biceps", ("machines",), ("wrist",), 10, 2.5),
    Lift("Band curls", "Stand on the band, elbows still. Curl your hands up, then lower slowly.",
         "arms", "biceps", ("bands",), ()),
    Lift("Dead bugs", "Lie on your back, arms up. Lower one arm and the opposite leg, then swap.",
         "core", "core"),
    Lift("Forearm plank", "Rest on your forearms, body in one line. Keep breathing.",
         "core", "core", (), ("shoulder", "back"), held=True),
]  # fmt: skip
BY_NAME = {lift.name: lift for lift in LIFTS}
KIN: dict[Pattern, tuple[Pattern, ...]] = {
    "squat": ("lunge",),
    "lunge": ("squat",),
    "hinge": ("glute",),
    "glute": ("hinge",),
    "push": ("fly",),
    "fly": ("push",),
    "press": ("raise",),
    "raise": ("press", "rear"),
    "rear": ("raise",),
    "pull": ("row",),
    "row": ("pull",),
}
"""Movements close enough to stand in for each other. All of them train the same muscle."""

# The movements of each day, most important first, because short sessions drop the last ones.
SPLITS: dict[SplitName, list[tuple[str, str, tuple[Pattern, ...]]]] = {
    "push_pull_legs": [
        ("push", "Push", ("push", "press", "fly", "raise", "triceps", "core")),
        ("pull", "Pull", ("pull", "row", "rear", "biceps", "core")),
        ("legs", "Legs", ("squat", "hinge", "lunge", "ham", "calf", "glute", "core")),
    ],
    "upper_lower": [
        ("upper", "Upper body", ("push", "row", "press", "pull", "biceps", "triceps", "raise")),
        ("lower", "Lower body", ("squat", "hinge", "lunge", "ham", "core", "calf", "glute")),
    ],
    "full_body": [
        ("full-a", "Full body A", ("squat", "push", "row", "core", "raise", "biceps", "calf")),
        ("full-b", "Full body B", ("hinge", "press", "pull", "lunge", "triceps", "core", "glute")),
    ],
}
FEWEST, MOST = 3, 7

# Sets, lowest and highest repetitions, and seconds of rest: for big lifts and for small ones.
DOSES: dict[Focus, tuple[tuple[int, int, int, int], tuple[int, int, int, int]]] = {
    "muscle": ((4, 8, 12, 90), (3, 10, 15, 60)),
    "strength": ((4, 5, 8, 150), (3, 8, 12, 75)),
    "fat_loss": ((3, 10, 15, 60), (3, 12, 15, 45)),
    "endurance": ((3, 12, 20, 45), (3, 15, 20, 30)),
    "general": ((3, 8, 12, 75), (2, 10, 15, 60)),
}
HOLD = (20, 40)
SECONDS_A_REP = 4


@dataclass(frozen=True)
class Needs:
    """Everything a plan depends on."""

    age: int
    focus: Focus
    lifted: Lifted
    place: Place
    equipment: frozenset[Kit]
    targets: frozenset[Muscle]
    split: SplitName | Literal["auto"]
    minutes: int
    days_a_week: int
    limits: frozenset[Area]
    stations: frozenset[Station] | None = None
    """What the player ticked. None if they never did."""
    busy: frozenset[Station] = frozenset()

    @property
    def careful(self) -> bool:
        """New lifters, teenagers and older players get machines and lighter ranges first."""
        return self.lifted == "never" or self.age < ADULT or self.age >= OLDER

    @property
    def kit(self) -> frozenset[Kit]:
        return frozenset(KITS) if self.place == "gym" else self.equipment

    @property
    def there(self) -> frozenset[Station]:
        """Every piece where they train, busy or not."""
        if self.stations is not None:
            return self.stations
        return frozenset(station for kit in self.kit for station in STATIONS_OF[kit])

    @property
    def free(self) -> frozenset[Station]:
        return self.there - self.busy


def choose_split(needs: Needs) -> SplitName:
    if needs.split != "auto":
        return needs.split
    if needs.days_a_week <= 3 or needs.careful:
        return "full_body"
    return "upper_lower" if needs.days_a_week == 4 else "push_pull_legs"


def fits(lift: Lift, needs: Needs) -> bool:
    return (
        needs.free.issuperset(lift.stations)
        and not needs.limits.intersection(lift.loads)
        and not (lift.hard and needs.careful)
    )


def ranked(lifts: Iterable[Lift], needs: Needs) -> list[Lift]:
    """The best first: barbells for people used to them, and weights before none."""

    def order(lift: Lift) -> tuple:
        weighted = bool(lift.kit)
        heavy = lift.hard and needs.lifted == "years" and needs.focus in ("strength", "muscle")
        machine = "machines" in lift.kit and needs.careful and needs.place == "gym"
        return (not weighted, not heavy, not machine)

    return sorted((lift for lift in lifts if fits(lift, needs)), key=order)


def match(lift: Lift, other: Lift) -> Literal["move", "close", "muscle"] | None:
    """How well `other` stands in for a lift. None if it trains something else."""
    if other.name == lift.name:
        return None
    if other.pattern == lift.pattern:
        return "move"
    if other.muscle != lift.muscle:
        return None
    return "close" if other.pattern in KIN.get(lift.pattern, ()) else "muscle"


def options(lift: Lift, needs: Needs, fair: bool = False) -> list[Lift]:
    """What a player could do instead: the same movement first, then a close one, then anything
    for the same muscle. A `fair` swap in the middle of a workout leaves the last kind out."""
    kinds = ("move", "close") if fair else ("move", "close", "muscle")
    # Nobody should meet a harder exercise just because a machine is taken.
    harder = not lift.hard and needs.lifted != "years"
    return [
        other
        for kind in kinds
        for other in sorted(
            ranked((o for o in LIFTS if match(lift, o) == kind), needs),
            key=lambda o: harder and o.hard,
        )
    ]


def dose(lift: Lift, needs: Needs) -> dict:
    sets, low, high, rest = DOSES[needs.focus][0 if lift.pattern in BIG else 1]
    if needs.careful:
        sets, low, high = max(2, sets - 1), max(8, low), max(12, high)
    if lift.muscle in needs.targets:
        sets += 1
    if lift.held:
        low, high = HOLD
    return {"name": lift.name, "sets": sets, "low": low, "high": high, "rest": rest}


def seconds(exercise: dict) -> int:
    """About how long an exercise takes, with its rests."""
    pace = 1 if BY_NAME[exercise["name"]].held else SECONDS_A_REP
    return exercise["sets"] * (exercise["high"] * pace + exercise["rest"])


def minutes(exercises: list[dict]) -> int:
    return max(1, round(sum(seconds(exercise) for exercise in exercises) / 60))


def build(needs: Needs) -> list[dict]:
    """The whole plan: each day with its exercises. The next one after the last starts again."""
    asked = {lift.pattern for lift in LIFTS if lift.muscle in needs.targets}
    days = []
    for key, name, patterns in SPLITS[choose_split(needs)]:
        # The two main movements always lead. After them come the muscles the player asked for.
        order = [*patterns[:2], *sorted(patterns[2:], key=lambda p: p not in asked)]
        chosen: list[dict] = []
        for pattern in order:
            found = ranked((lift for lift in LIFTS if lift.pattern == pattern), needs)
            lift = next((x for x in found if x.name not in {c["name"] for c in chosen}), None)
            if lift is None:
                continue
            exercise = dose(lift, needs)
            if len(chosen) >= MOST:
                break
            if len(chosen) >= FEWEST and minutes([*chosen, exercise]) > needs.minutes:
                continue
            chosen.append(exercise)
        # Sore places can empty a day. Fill it with whatever is still safe.
        for lift in ranked(LIFTS, needs):
            if len(chosen) >= FEWEST:
                break
            if lift.name not in {c["name"] for c in chosen}:
                chosen.append(dose(lift, needs))
        while len(chosen) > 1 and minutes(chosen) > needs.minutes:
            biggest = max(chosen, key=lambda exercise: exercise["sets"])
            if biggest["sets"] <= 2:
                break
            biggest["sets"] -= 1
        days.append({"key": key, "name": name, "exercises": chosen})
    return days


# Adapting to what really happened

LONG_AWAY = 14
LIGHTER = 0.9
TOO_HARD = 5
MOST_REPS = 30
MOST_SECONDS = 120
Why = Literal["first", "up", "same", "down", "back", "recover"]


def rounded(weight: float, lift: Lift) -> float:
    step = lift.step or 1
    return max(step, round(weight / step) * step)


def suggest(exercise: dict, past: list[dict], *, days_away: int, tired: bool) -> dict:
    """What to do this time, from the last sessions of this exercise, newest first.

    Each session is {"sets": [(reps, weight)], "effort": 1 to 5}.
    """
    lift = BY_NAME[exercise["name"]]
    low, high, sets = exercise["low"], exercise["high"], exercise["sets"]
    if not past:
        return {**exercise, "weight": lift.start, "why": "first"}
    last = past[0]
    weight = max(w for _, w in last["sets"])
    if days_away >= LONG_AWAY:
        light = rounded(weight * LIGHTER, lift) if weight else 0
        return {**exercise, "sets": max(2, sets - 1), "weight": light, "why": "back"}
    if tired or last["effort"] == TOO_HARD:
        return {**exercise, "sets": max(2, sets - 1), "weight": weight, "why": "recover"}
    reps = [r for r, w in last["sets"] if w == weight]
    if len(last["sets"]) >= sets and min(r for r, _ in last["sets"]) >= high:
        if weight and lift.step:
            return {**exercise, "weight": weight + lift.step, "why": "up"}
        most, more = (MOST_SECONDS, 5) if lift.held else (MOST_REPS, 2)
        goal = min(most, max(high, min(reps)) + more)
        return {**exercise, "low": max(low, goal - (high - low)), "high": goal,
                "weight": weight, "why": "up"}  # fmt: skip
    # Twice below the range with the same weight means it is too heavy.
    if weight and lift.step and len(past) > 1 and all(missed(session, low) for session in past[:2]):
        return {**exercise, "weight": rounded(weight * LIGHTER, lift), "why": "down"}
    return {**exercise, "weight": weight, "why": "same"}


def ease(size: dict, planned: int, why: str, *, lighter: bool = False) -> dict:
    """The same exercise on a day that should be easier: one set less than planned and no step up.
    Lighter also takes weight off and leaves two sets."""
    lift = BY_NAME[size["name"]]
    weight, sets = size["weight"], max(2, planned - 1)
    if size["why"] == "up" and weight and lift.step:
        weight -= lift.step
    if lighter:
        sets = 2
        weight = rounded(weight * LIGHTER, lift) if weight else 0
    return {**size, "sets": min(size["sets"], sets), "weight": weight, "why": why}


def missed(session: dict, low: int) -> bool:
    return sum(reps < low for reps, _ in session["sets"]) * 2 > len(session["sets"])


def strength(reps: int, weight: float) -> float:
    """One number for a set, to compare it with others: the weight that could be lifted once,
    by Epley's formula. Past 12 repetitions it means little, so more do not count."""
    return round(weight * (1 + min(reps, 12) / 30), 1) if weight else float(reps)
