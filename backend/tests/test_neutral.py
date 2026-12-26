"""A mentor must not guess whether the player is a man or a woman."""

import pytest
import yaml

from levelup import neutral
from levelup.languages import LANGUAGES
from levelup.packs import load_packs
from levelup.settings import BACKEND_DIR

GUESSES = {
    "hindi": ["तुम क्या कर रहे हो?", "कल भी यही करोगी।", "अब खड़े हो जाओ।", "तुम स्विच नहीं दबाते।"],
    "hinglish": ["तुम excuses बना रहे हो।", "Shoes कब पहनोगे?"],
    "marathi": ["असं तूच म्हणालास.", "तू काय करतोस, फक्त बसतेस.", "उभा राहा!", "तुझ्यासारखा आळशी."],
    "punjabi": ["ਬਣਾ ਰਿਹਾ ਹੈਂ।", "ਤੂੰ ਕਹਿੰਦਾ ਸੀ।", "ਤੂੰ ਬਣਨਾ ਚਾਹੁੰਦਾ ਸੀ।", "ਤੂੰ ਖੜ੍ਹਾ ਹੈਂ।", "ਬੱਸ ਬੈਠਾ ਰਿਹਾ।"],
    "telugu": ["నువ్వు అజేయురాలిగా మారాలి."],
    "gujarati": ["તું અત્યારે પલંગમાં સૂઈ રહ્યો છે.", "હવે ઊભી થા."],
}  # fmt: skip
NEUTRAL = {
    "hindi": ["तुमने बहाना बनाया।", "पड़ोसी हँसते हैं।", "यह उपयोगी है।", "योगी जी हँस रहे हैं।"],
    "marathi": ["तू शूज घातले नाहीस.", "ऊठ, शूज घाल.", "काकू हसतात."],
    "punjabi": ["ਤੂੰ ਕੁਝ ਨਹੀਂ ਕੀਤਾ।", "ਉੱਠ, ਬੂਟ ਪਾ।", "ਆਂਟੀ ਹੱਸ ਰਹੀ ਹੈ।"],
    "gujarati": ["તેં કંઈ નથી કર્યું.", "ઊભા થાઓ.", "તું બહાનાં બનાવે છે."],
    "telugu": ["నువ్వు ఏం చేస్తున్నావ్?"],
}  # fmt: skip


@pytest.mark.parametrize(("language", "line"), [(k, x) for k, v in GUESSES.items() for x in v])
def test_wording_that_guesses_is_found(language, line):
    assert neutral.guesses(line, language)


@pytest.mark.parametrize(("language", "line"), [(k, x) for k, v in NEUTRAL.items() for x in v])
def test_ordinary_wording_is_left_alone(language, line):
    assert neutral.guesses(line, language) == []


@pytest.mark.parametrize("language", LANGUAGES)
def test_nothing_prewritten_guesses(language):
    script = yaml.safe_load((BACKEND_DIR / "coach.yaml").read_text("utf-8"))[language]
    lines = [*script["how"].values(), *(x for m in script["mentors"].values() for x in m.values())]
    lines += dict(LANGUAGES[language].replies).values()
    for pack in load_packs().values():
        lines += [pack.greeting[language], pack.comeback.greeting[language]]
        lines += pack.mentor.examples[language]
    assert [line for line in lines if neutral.guesses(line, language)] == []


def test_a_guessing_sentence_is_dropped_only_if_enough_is_left():
    line = "कल से? तुम सो रहे हो। जूते पहनो!"
    assert neutral.drop_guesses(line, "hindi") == "कल से? जूते पहनो!"
    assert neutral.drop_guesses("तुम सो रहे हो। उठो!", "hindi") == "तुम सो रहे हो। उठो!"


def test_a_guessing_reply_is_rewritten_before_it_is_spoken(client, sarvam):
    sarvam.lines = ["तुम सो रहे हो। उठो!", "नींद जीत रही है। उठो!"]
    guest = {"universe": "naruto", "language": "hindi", "text": "कल से"}
    response = client.post("/api/v1/try/text", json=guest)
    assert "नींद जीत रही है। उठो!" in response.text and "रहे हो" not in response.text
