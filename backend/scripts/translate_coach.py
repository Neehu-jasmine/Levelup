"""Translate the spoken workout instructions with Sarvam.

Only lines missing from coach.yaml are translated, so corrections made by hand stay. When an
instruction changes, delete its old lines there first.

uv run python scripts/translate_coach.py
"""

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from itertools import batched
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from levelup.coach import ALL_EXERCISES, key
from levelup.languages import LANGUAGES
from levelup.sarvam import Sarvam, SarvamError
from levelup.settings import BACKEND_DIR, get_settings

ORDERS = """Translate what a fitness coach says out loud to one person during a workout.
Write {language}. The coach is calm and clear here. Speak to them directly and never \
guess if they are a man or a woman. Keep left, right, numbers, directions and body \
parts exactly right. Common English words such as "plank" may stay. Answer \
with the translation only: exactly one line for each line you are given, in the same order."""

MENTORS = {
    "naruto": {
        "halfway": "Halfway done. I did not expect this. Do not stop now.",
        "last": "Last one. Slow is fine. Finish it.",
    },
    "avengers": {
        "halfway": "Fifty percent complete. My prediction was wrong. Continue.",
        "last": "Final exercise. The prediction is being corrected.",
    },
    "harry_potter": {
        "halfway": "Halfway! And I had already written absent next to your name! Carry on!",
        "last": "The last one! Breathe, and do it properly!",
    },
}

if __name__ == "__main__":
    sarvam = Sarvam(get_settings().sarvam_api_key)
    path = BACKEND_DIR / "coach.yaml"
    kept = yaml.safe_load(path.read_text(encoding="utf-8"))
    english = {
        "how": {key(exercise.name): exercise.how for exercise in ALL_EXERCISES},
        "mentors": MENTORS,
    }

    def translate(job: tuple[str, tuple[str, ...]]) -> list[str]:
        """Several lines at a time, because Sarvam allows only so many requests a minute."""
        language, lines = job
        orders = ORDERS.format(language=LANGUAGES[language].writing_rule)
        while True:
            try:
                answer = sarvam.talk(orders, "\n".join(lines), longest=2000)
            except SarvamError as error:
                if error.out_of_credits:
                    raise
                time.sleep(10)
                continue
            translated = [line.strip() for line in answer.splitlines() if line.strip()]
            if len(translated) == len(lines):
                print(language, "+", len(lines), flush=True)
                return translated

    others = [name for name in LANGUAGES if name != "english"]
    done = {}
    for language in others:
        old = kept.get(language, {"how": {}, "mentors": {}})
        for name, text in english["how"].items():
            if name in old["how"]:
                done[language, text] = old["how"][name]
        for slug, said in MENTORS.items():
            for name, text in said.items():
                if name in old["mentors"].get(slug, {}):
                    done[language, text] = old["mentors"][slug][name]
    lines = [*english["how"].values(), *(line for m in MENTORS.values() for line in m.values())]
    jobs = [
        (language, batch)
        for language in others
        for batch in batched([line for line in lines if (language, line) not in done], 8)
    ]
    with ThreadPoolExecutor(2) as workers:
        done |= {
            (language, line): translated
            for (language, batch), answer in zip(jobs, workers.map(translate, jobs), strict=True)
            for line, translated in zip(batch, answer, strict=True)
        }
    result = {"english": english}
    for language in others:
        result[language] = {
            "how": {name: done[language, text] for name, text in english["how"].items()},
            "mentors": {
                slug: {name: done[language, text] for name, text in said.items()}
                for slug, said in MENTORS.items()
            },
        }
    path.write_text(
        yaml.safe_dump(result, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8"
    )
