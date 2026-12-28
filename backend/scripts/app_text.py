"""Every line the app itself shows, in English. These are the keys of the word lists in
frontend/public/text, so this is what has to be translated."""

import ast
import re
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
FRONTEND = BACKEND.parent / "frontend"
TEXT = FRONTEND / "public" / "text"
sys.path.insert(0, str(BACKEND))

from levelup import (  # noqa: E402
    awards,
    dreams,
    feedback,
    guilds,
    gym,
    habits,
    journey,
    main,
    players,
    promises,
    quests,
    recovery,
    reminders,
    steps,
    training,
    visits,
)
from levelup.coach import ALL_EXERCISES  # noqa: E402
from levelup.packs import load_packs  # noqa: E402
from levelup.progression import GEAR  # noqa: E402

LITERAL = r'"((?:[^"\\]|\\.)*)"'
CALLS = [
    re.compile(rf"\bt\(\s*{LITERAL}"),
    re.compile(rf"\bplural\([^\"]*?,\s*{LITERAL},\s*{LITERAL}"),
]
FIELDS = re.compile(rf"\b(?:label|note|text|pitch|manner|enter): {LITERAL}")
LISTS = re.compile(
    r"^(?:export )?const (?:STATUS|SIGNS|EXCUSES|KINDS|CHANGES|EFFORTS|REASONS|PROBLEMS|MATCHES"
    r"|YES|NO|WORDS|DIFFICULTY)\b"
    r".*?[}\]];",
    re.S | re.M,
)
# These hold other languages, or names that stay as they are.
OTHER_LANGUAGES = re.compile(r"^export const LANGUAGES.*?^\];|sample: \{.*?\}", re.S | re.M)

OBJECTIVES = [
    "{n} min",
    "Train on {n} day this week",
    "Train on {n} days this week",
    "Train on {n} day this month",
    "Train on {n} days this month",
    "Train for {n} minutes in all",
    "Train for {n} minutes in all this month",
    "Finish two different kinds of mission",
    "Tell your mentor “watch me”, then finish that day’s mission",
    "Finish today’s mission or a gym workout",
    "Leave nothing out: every round or every set",
    "Finish a workout before 6 in the evening",
    "Train, then tell your mentor what you’re proud of",
    "Walk {n} steps today",
    "Walk {n} steps in one walk",
    "Walk {n} steps this week",
    "Do {n} gym workout this week",
    "Do {n} gym workouts this week",
    "Do {n} gym workout this month",
    "Do {n} gym workouts this month",
    "Log {n} sets at the gym this week",
    "Beat one of your own gym records",
    "Finish {n} strength mission this week",
    "Finish {n} strength missions this week",
    "Finish {n} stamina mission this week",
    "Finish {n} stamina missions this week",
    "Finish {n} mobility mission this week",
    "Finish {n} mobility missions this week",
]


def on_screens() -> list[str]:
    found = []
    for folder in ("app", "components", "worlds", "lib"):
        for path in sorted((FRONTEND / folder).rglob("*.ts*")):
            code = OTHER_LANGUAGES.sub("", path.read_text(encoding="utf-8"))
            for pattern in (*CALLS, FIELDS):
                for match in pattern.finditer(code):
                    found += match.groups()
            for block in LISTS.findall(code):
                found += re.findall(LITERAL, block.split("=", 1)[1])
    return found


def from_the_server() -> list[str]:
    exercises = [line for e in ALL_EXERCISES for line in (e.name, e.how)]
    packs = load_packs().values()
    briefings = [story.briefing for pack in packs for story in pack.missions.values()]
    badges = [badge.story for pack in packs for badge in pack.badges.values()]
    return [
        *exercises,
        *briefings,
        *badges,
        *(pack.boss.story for pack in packs),
        *(condition for _, condition in awards.BADGES.values()),
        *(mission.title for day in journey.DAYS for mission in day.missions),
        *(name for _, name, _ in GEAR),
        *(name for _, name, _ in quests.EFFECTS),
        quests.LOCKED,
        guilds.STORY,
        guilds.NO_SUCH_CODE,
        guilds.FULL,
        guilds.HAVE_ONE,
        guilds.NO_SQUAD,
        guilds.NOT_YOURS,
        guilds.BAD_NAME,
        *OBJECTIVES,
        *problems(),
        promises.HEALTH,
        promises.UNSAFE,
        dreams.UNSAFE,
        feedback.ENOUGH,
        "Write something first.",
        players.ADULTS_ONLY,
        training.NOT_A_LIFT,
        training.STRAINS,
        training.RESTING,
        training.FAT_LOSS_ADULTS,
        training.WRONG_AGE,
        training.NO_SETS,
        main.NO_PLAN,
        main.NOT_UNDER_WAY,
        visits.LATE_TICKET,
        visits.NOT_A_PHOTO,
        visits.TOO_DARK,
        visits.USED_BEFORE,
        visits.ALREADY_IN,
        visits.DONE_TODAY,
        visits.RESTING,
        visits.NO_ROOM,
        visits.NO_VISIT,
        recovery.CHECK_IN_FIRST,
        habits.TOO_MANY,
        habits.HAVE_IT,
        habits.NOT_YOURS,
        habits.COUNTS_ITSELF,
        habits.WRONG_DAY,
        habits.NO_NAME,
        habits.NO_SUCH_MONTH,
        habits.WRONG_PLAN,
        habits.WRONG_AMOUNT,
        reminders.NO_DEVICE,
        reminders.ENOUGH_TRIES,
        "This browser can’t get reminders.",
        steps.TOO_MANY,
        steps.TOO_FAST,
        steps.NO_WALK,
        steps.NO_STEPS,
        *(day[1] for split in gym.SPLITS.values() for day in split),
    ]


def problems() -> list[str]:
    """What the server says when something can't be done."""
    found = []
    for name in ("main", "accounts", "players", "training"):
        tree = ast.parse((BACKEND / "levelup" / f"{name}.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                if node.func.id in ("HTTPException", "problem", "ValueError"):
                    found += [sentence(part) for part in node.args]
            elif isinstance(node, ast.Dict):
                keys = [getattr(key, "value", None) for key in node.keys]
                if "message" in keys:
                    found.append(sentence(node.values[keys.index("message")]))
            elif isinstance(node, ast.IfExp):
                found.append(sentence(node.body))
    wall = [
        "Your wall is full. Take one dream down first.",
        "There’s no room for new pictures right now.",
    ]
    return [line for line in found if line] + wall


def sentence(node: ast.expr) -> str:
    text = node.value if isinstance(node, ast.Constant) else ""
    return text if isinstance(text, str) and re.search(r"[a-z] .*\.$", text) else ""


def every_line() -> list[str]:
    """Without anything that has no words in it."""
    lines = dict.fromkeys([*on_screens(), *from_the_server()])
    return [line for line in lines if has_words(line)]


def has_words(line: str) -> bool:
    if line.startswith(("#", "SARVAM_API_KEY")) or re.fullmatch(r"[a-z]+-[a-z]+", line):
        return False
    return bool(re.search("[a-z]{2}", re.sub(r"\{\w+\}", "", line)))


def slots(line: str) -> list[str]:
    return sorted(re.findall(r"\{\w+\}", line))


if __name__ == "__main__":
    print("\n".join(every_line()))
