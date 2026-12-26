"""Translate what the mentor answers to spoken orders during a workout (live.yaml) with Sarvam.

The English lines in live.yaml are the original. Only missing lines are translated, so corrections
made by hand stay. When an English line changes, delete its translations first.

uv run python scripts/translate_live.py
"""

import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from levelup.languages import LANGUAGES
from levelup.sarvam import Sarvam, SarvamError
from levelup.settings import BACKEND_DIR, get_settings

ORDERS = """Translate what a fitness coach says out loud to one person during a gym workout.
Write {language}. Short, natural and spoken, the way friends talk in a gym, never formal. Speak to \
one person directly and never guess if they are a man or a woman. Keep the English words "set", \
"reps", "timer", "workout", "exercise", "XP" and "save" if people say them that way. Keep \
everything in curly brackets exactly as it is. Answer with the translation only: exactly one line \
for each line you are given, in the same order."""


def holes(line: str) -> list[str]:
    return sorted(re.findall(r"\{[^}]*\}", line))


if __name__ == "__main__":
    sarvam = Sarvam(get_settings().sarvam_api_key)
    path = BACKEND_DIR / "live.yaml"
    kept = yaml.safe_load(path.read_text(encoding="utf-8"))
    english = kept["english"]

    def translate(language: str) -> dict[str, str]:
        done = kept.get(language, {})
        missing = {key: line for key, line in english.items() if key not in done}
        orders = ORDERS.format(language=LANGUAGES[language].writing_rule)
        for _ in range(8 if missing else 0):
            try:
                answer = sarvam.talk(orders, "\n".join(missing.values()), longest=2000)
            except SarvamError as error:
                if error.out_of_credits:
                    raise
                time.sleep(10)
                continue
            lines = [line.strip() for line in answer.splitlines() if line.strip()]
            if [holes(line) for line in lines] == [holes(line) for line in missing.values()]:
                done |= dict(zip(missing, lines, strict=True))
                print(language, "+", len(lines), flush=True)
                break
        else:
            if missing:
                raise SystemExit(f"{language}: no usable translation. Run this again.")
        return {key: done[key] for key in english}

    others = [name for name in LANGUAGES if name != "english"]
    with ThreadPoolExecutor(2) as workers:
        result = {
            "english": english,
            **dict(zip(others, workers.map(translate, others), strict=True)),
        }
    path.write_text(
        yaml.safe_dump(result, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8"
    )
