"""The app's own words in every language: frontend/public/text."""

import json
import sys

import pytest

from levelup.languages import LANGUAGES
from levelup.settings import BACKEND_DIR

sys.path.insert(0, str(BACKEND_DIR / "scripts"))

from app_text import TEXT, every_line  # noqa: E402
from translate_app import fault  # noqa: E402

LINES = every_line()
OTHERS = [name for name in LANGUAGES if name != "english"]


def test_lines_are_found_on_screens_and_the_server():
    assert "This hurts" in LINES
    assert "Final Boss roasts are for players aged 18 and over." in LINES
    assert "Train on {n} days this week" in LINES


@pytest.mark.parametrize("language", OTHERS)
def test_every_line_is_translated(language):
    words = json.loads((TEXT / f"{language}.json").read_text(encoding="utf-8"))
    assert [line for line in LINES if line not in words] == []
    assert [line for line in words if line not in LINES] == []


@pytest.mark.parametrize("language", OTHERS)
def test_translations_keep_the_rules(language):
    words = json.loads((TEXT / f"{language}.json").read_text(encoding="utf-8"))
    assert {line: why for line, text in words.items() if (why := fault(line, text, language))} == {}


@pytest.mark.parametrize("language", OTHERS)
def test_the_emergency_number_is_never_lost(language):
    words = json.loads((TEXT / f"{language}.json").read_text(encoding="utf-8"))
    assert all("112" in text for line, text in words.items() if "112" in line)
