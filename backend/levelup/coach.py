"""The mentor's voice during a workout: how to do each exercise, in the player's language.

The words are fixed and live in coach.yaml, so nothing is made up while somebody is moving. Each
line is spoken by Sarvam the first time anyone needs it and kept in the database after that.
"""

import re
from functools import lru_cache

import yaml
from psycopg import Connection

from levelup.gym import LIFTS
from levelup.languages import LANGUAGES, Strict
from levelup.missions import COOL_DOWN, EXERCISES, WARM_UP
from levelup.packs import Pack
from levelup.sarvam import Sarvam
from levelup.settings import BACKEND_DIR

_missions = [*WARM_UP, *EXERCISES, *COOL_DOWN]
_known = {exercise.name for exercise in _missions}
# Some gym exercises are in the missions too.
ALL_EXERCISES = [*_missions, *(lift for lift in LIFTS if lift.name not in _known)]
MENTOR_LINES = ("halfway", "last")
NAME_ONLY = "-name"
"""After an exercise's key: only announce it. How to do it is said when somebody asks."""


def key(name: str) -> str:
    return re.sub(r"[^a-z]+", "-", name.lower())


class Script(Strict):
    how: dict[str, str]
    """What to do, by exercise."""
    mentors: dict[str, dict[str, str]]
    """What each mentor says halfway and before the last exercise."""


@lru_cache
def scripts() -> dict[str, Script]:
    text = (BACKEND_DIR / "coach.yaml").read_text(encoding="utf-8")
    return {name: Script.model_validate(script) for name, script in yaml.safe_load(text).items()}


def instructions(language: str) -> dict[str, str]:
    """How to do each exercise, by its English name."""
    how = scripts()[language].how
    return {exercise.name: how[key(exercise.name)] for exercise in ALL_EXERCISES}


def told(language: str) -> str:
    """Every exercise and how to do it, for a mentor who is asked."""
    return " ".join(f"{name}: {how}" for name, how in instructions(language).items())


def words(line: str, universe: str, language: str) -> str | None:
    """What the mentor says for a line, or None if there is no such line."""
    script = scripts()[language]
    if line in MENTOR_LINES:
        return script.mentors[universe][line]
    just_the_name = line.endswith(NAME_ONLY)
    line = line.removesuffix(NAME_ONLY)
    name = next((exercise.name for exercise in ALL_EXERCISES if key(exercise.name) == line), None)
    if name and just_the_name:
        return f"{name}!"
    return name and f"{name}. {script.how[line]}"


def recording(
    connection: Connection, sarvam: Sarvam, pack: Pack, language: str, text: str
) -> bytes:
    kept = connection.execute(
        "select audio from coach_audio where universe = %s and language = %s and words = %s",
        [pack.slug, language, text],
    ).fetchone()
    if kept:
        return kept["audio"]
    audio = b"".join(sarvam.speak(text, LANGUAGES[language], pack.voices[language]))
    connection.execute(
        "insert into coach_audio values (%s, %s, %s, %s) on conflict do nothing",
        [pack.slug, language, text, audio],
    )
    return audio
