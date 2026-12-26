"""Translate the mentor's reminders (reminders.yaml) with Sarvam.

The English lines are the original. Only missing lines are translated, so corrections made by hand
stay. When an English line changes, delete its translations first.

uv run python scripts/translate_reminders.py
"""

import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from translate_app import FORMAL, MODEL

from levelup.languages import LANGUAGES, well_formed
from levelup.neutral import guesses
from levelup.sarvam import Sarvam, SarvamError
from levelup.settings import BACKEND_DIR, get_settings

ORDERS = """Translate short phone notifications from a fitness game, where a mentor teases one \
friend into exercising. Write {language}. Keep the joke, and make it sound like something a funny \
friend from that region would really send, never a literal translation. Speak to one person \
directly and informally, and never guess if they are a man or a woman. The mentor says "I" and may \
be a man or a woman. "Mission" is today's workout. A "point" goes to the player for training \
and to the mentor when the player skips. Keep {{name}}, {{minutes}} and {{n}} exactly as they are; \
{{n}} is a number of days. {about}
Each line is a number, a bar and the English. Answer with the same numbers and a bar, then only \
the translation, one line each."""
ABOUT = {
    "naruto": "This mentor is Captain Goro, a man: gruff, blunt, few words, secretly fond of the "
    "player.",
    "avengers": "This mentor is VANTA, a machine: cold, calm, dry, like a mission log. No word may "
    "show if VANTA is a man or a woman.",
    "harry_potter": "This mentor is Professor Quill, a woman who complains fast and dramatically. "
    "Owls carry her letters, and a broom flies.",
    "friendly": "The tone is warm and light. Three mentors use these lines, so no word may show if "
    "the speaker is a man or a woman.",
}
NEUTRAL = {"avengers", "friendly"}
SPEAKER = re.compile(
    r"रह[ाी] (?:हूँ|हूं)|[तग][ाी] (?:हूँ|हूं)|[ूऊ][ँं]ग[ाी]"
    r"|मैं [^।!,]*(?:गया|गई|आया|आई)(?=[ !।,])"
)
"""Hindi verbs that show who is speaking."""
HOLES = re.compile(r"\{\w+\}")
MOST_LETTERS = 180


def flat(tree: dict | list | str, path: tuple = ()) -> dict[tuple, str]:
    if isinstance(tree, str):
        return {path: tree}
    parts = tree.items() if isinstance(tree, dict) else enumerate(tree)
    return {key: line for name, part in parts for key, line in flat(part, (*path, name)).items()}


def grown(tree: dict | list | str, words: dict[tuple, str], path: tuple = ()):
    """The same tree with other words in it."""
    if isinstance(tree, str):
        return words[path]
    if isinstance(tree, list):
        return [grown(part, words, (*path, n)) for n, part in enumerate(tree)]
    return {name: grown(part, words, (*path, name)) for name, part in tree.items()}


def fault(english: str, line: str, language: str, topic: str) -> str:
    if sorted(HOLES.findall(line)) != sorted(HOLES.findall(english)):
        return "slots"
    words = HOLES.sub("", line)
    if re.search(r"[{}|/]", words) or len(line) > MOST_LETTERS:
        return "stray marks or too long"
    if re.search(FORMAL[language], line.replace("अपने आप", "")):
        return "formal"
    if guesses(line, language) or topic in NEUTRAL and SPEAKER.search(line):
        return "shows a gender"
    letters = [letter for letter in words if letter.isalpha()]
    if sum(letter.isascii() for letter in letters) > len(letters) * 0.8:
        return "written in English letters"
    return "" if well_formed(words, LANGUAGES[language]) else "wrong script"


if __name__ == "__main__":
    sarvam = Sarvam(get_settings().sarvam_api_key)
    path = BACKEND_DIR / "reminders.yaml"
    source = path.read_text(encoding="utf-8")
    notes = source[: source.index("english:")]
    kept = yaml.safe_load(source)
    english = flat(kept["english"])

    def translate(language: str) -> dict:
        done = {key: line for key, line in flat(kept.get(language, {})).items() if line}
        for _ in range(6):
            missing = [key for key in english if key not in done]
            for topic in dict.fromkeys(key[0] for key in missing):
                keys = [key for key in missing if key[0] == topic]
                about = ABOUT.get(topic, "These are buttons and kind messages: no jokes.")
                orders = ORDERS.format(language=LANGUAGES[language].writing_rule, about=about)
                asked = "\n".join(f"{n}|{english[key]}" for n, key in enumerate(keys, 1))
                try:
                    answer = sarvam.talk(orders, asked, longest=3000, model=MODEL, temperature=0.5)
                except SarvamError as error:
                    if error.out_of_credits:
                        raise
                    time.sleep(8)
                    continue
                for row in answer.splitlines():
                    number, _, line = row.partition("|")
                    if number.strip().isdigit() and 0 < int(number) <= len(keys):
                        key = keys[int(number) - 1]
                        if not fault(english[key], line.strip(), language, topic):
                            done[key] = line.strip()
        missing = [line for key, line in english.items() if key not in done]
        print(language, f"has no usable translation for {missing}" if missing else "done")
        # What is missing stays empty, so that running this again fills it in.
        return grown(kept["english"], {key: done.get(key, "") for key in english})

    others = [name for name in LANGUAGES if name != "english"]
    with ThreadPoolExecutor(3) as workers:
        words = dict(zip(others, workers.map(translate, others), strict=True))
    body = yaml.safe_dump(
        {"english": kept["english"], **words},
        allow_unicode=True,
        sort_keys=False,
        width=100,
    )
    path.write_text(notes + body, encoding="utf-8")
