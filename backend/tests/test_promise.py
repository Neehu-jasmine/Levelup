"""The New Year promise: hearing it, reading it, checking it and holding the player to it."""

from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from levelup import promises
from levelup import sarvam as sarvam_module
from levelup.db import get_pool
from levelup.languages import LANGUAGES, well_formed
from levelup.packs import load_packs
from levelup.sarvam import REPORT_MODEL, Sarvam, SarvamError
from tests.conftest import CALM, MONDAY
from tests.test_api import events
from tests.test_journey import board, train
from tests.test_rpg import excuse, say

PROMISE = "/api/v1/promise"
RUN = {"words": "Run a 5K by March", "by": "2027-03-31", "training_days": [0, 1, 3, 5]}
TODAY = date(2026, 12, 25)


def promise(player, sarvam, scores=None, **changes):
    sarvam.message_scores = {**CALM, **(scores or {})}
    return player.put(PROMISE, json=RUN | changes)


def hear(player):
    return player.post(f"{PROMISE}/voice", files={"clip": ("clip", b"clip", "audio/webm")})


def photo(player, mime="image/jpeg", size=10):
    return player.post(f"{PROMISE}/photo", files={"picture": ("page", b"x" * size, mime)})


def report(player):
    return events(player.post(f"{PROMISE}/report"))


# Hearing and reading


def test_a_spoken_resolution_comes_back_to_confirm_and_is_not_saved(asha, sarvam):
    sarvam.dictated = (
        "This year I will run a 5K by March, four days a week.",
        '{"words": "I will run a 5K by March", "days_per_week": 4, "by": "2027-03-31"}',
    )
    body = hear(asha).json()
    assert body["ideas"] == [
        {
            "words": "I will run a 5K by March",
            "days_per_week": 4,
            "by": "2027-03-31",
            "exercise": True,
        }
    ]
    assert body["steps"][0]["step"] == "dictated"
    assert "Today is 2026-12-07" in sarvam.rules
    assert board(asha)["promise"] is None


@pytest.mark.parametrize("answer", ["", "not json", "{broken", "[]", '{"words": null}'])
def test_the_finished_text_is_used_when_the_fields_are_no_use(answer):
    assert promises.heard("I will run", answer, TODAY).words == "I will run"


def test_silence_is_not_a_promise(asha, sarvam):
    sarvam.dictated = ("", "")
    assert hear(asha).status_code == 422


@pytest.mark.parametrize("days", [0, 1, 8, -3, "four", None])
def test_impossible_days_are_dropped(days):
    assert promises.idea({"words": "Run", "days_per_week": days}, TODAY).days_per_week is None


@pytest.mark.parametrize("by", ["2020-01-01", "2026-12-25", "2099-01-01", "March", None])
def test_impossible_deadlines_are_dropped(by):
    assert promises.idea({"words": "Run", "by": by}, TODAY).by is None


def test_a_photographed_list_puts_exercise_first(asha, sarvam):
    sarvam.page = {
        "resolutions": [
            {"words": "Read 12 books", "exercise": False},
            {"words": "Gym 4 days a week", "exercise": True, "days_per_week": 4},
            {"words": "  ", "exercise": True},
        ]
    }
    body = photo(asha).json()
    assert [idea["words"] for idea in body["ideas"]] == ["Gym 4 days a week", "Read 12 books"]
    assert body["steps"][0]["step"] == "read"


def test_pictures_that_cannot_be_used_are_refused(asha, sarvam):
    assert photo(asha, mime="application/pdf").status_code == 415
    assert photo(asha, size=4_000_001).status_code == 413
    assert photo(asha).status_code == 422  # nothing written on it
    sarvam.broken = {"read_page"}
    assert photo(asha).status_code == 502


def test_only_players_can_use_it(client):
    assert hear(client).status_code == 401
    assert photo(client).status_code == 401
    assert client.put(PROMISE, json=RUN).status_code == 401


# Saving


def test_a_promise_is_kept_with_its_date_and_sets_the_training_days(asha, sarvam):
    body = promise(asha, sarvam).json()
    assert body["promise"] == {
        "words": "Run a 5K by March",
        "by": "2027-03-31",
        "made_on": "2026-12-07",
        "day": 0,
        "trained": 0,
        "missed": 0,
    }
    assert body["player"]["training_days"] == [0, 1, 3, 5]
    assert board(asha)["promise"] == body["promise"]


def test_a_new_promise_replaces_the_old_one_and_it_can_be_dropped(asha, sarvam):
    promise(asha, sarvam)
    assert promise(asha, sarvam, words="Yoga daily").json()["promise"]["words"] == "Yoga daily"
    assert asha.delete(PROMISE).json()["promise"] is None


def test_forgetting_everything_drops_the_promise(asha, sarvam):
    promise(asha, sarvam)
    asha.delete("/api/v1/memory")
    assert board(asha)["promise"] is None


@pytest.mark.parametrize(
    "scores",
    [{"unwell": 0.9}, {"hard_time": 0.9}, {"unsafe": 0.9}, {"crisis": 0.9}, {"emergency": 0.9}],
)
def test_health_hard_times_and_danger_are_never_saved(asha, sarvam, scores):
    response = promise(asha, sarvam, scores)
    assert response.status_code == 422 and response.json()["detail"]
    with get_pool().connection() as connection:
        assert connection.execute("select 1 from promises").fetchone() is None


def test_the_word_list_alone_stops_a_promise_about_pain(asha, sarvam):
    assert promise(asha, sarvam, words="Train even when my knee hurts").status_code == 422


def test_an_unchecked_promise_is_not_saved(asha, sarvam):
    sarvam.broken = {"judge"}
    assert promise(asha, sarvam).status_code == 502
    assert board(asha)["promise"] is None


@pytest.mark.parametrize(
    "changes",
    [{"words": " a "}, {"words": "x" * 161}, {"by": "2020-01-01"}, {"training_days": [1]}],
)
def test_impossible_promises_are_refused(asha, sarvam, changes):
    assert promise(asha, sarvam, **changes).status_code == 422


# Holding them to it


def test_an_excuse_meets_the_promise_and_its_date(asha, sarvam, clock):
    promise(asha, sarvam)
    clock(MONDAY + timedelta(days=3))
    excuse(asha, sarvam, "no time today", "no_time")
    prompt = sarvam.prompts[-1]
    assert "On 7 December, 3 days ago, they made you a New Year promise" in prompt
    assert "«Run a 5K by March»" in prompt
    assert "skipped 1 planned day since then" in prompt  # Tuesday. Wednesday is a day off.


def test_the_promise_takes_every_second_roast_off(asha, sarvam):
    promise(asha, sarvam)
    seen = []
    for _ in range(4):
        excuse(asha, sarvam)
        seen.append("New Year promise" in sarvam.prompts[-1])
    assert seen == [True, False, True, False]


def test_a_promise_about_weight_is_never_repeated(asha, sarvam, clock):
    promise(asha, sarvam, {"about_body": 0.9}, words="Lose 10 kilos")
    excuse(asha, sarvam)
    assert "Say 'your promise'" in sarvam.prompts[-1]
    train(asha, clock)
    asha.post("/api/v1/companion/victory")
    say(asha, sarvam, "what did I promise?")
    report(asha)
    assert not any("10 kilos" in prompt for prompt in sarvam.prompts)


def test_the_promise_is_never_used_against_someone_in_pain_or_in_doubt(asha, sarvam):
    promise(asha, sarvam)
    say(asha, sarvam, "I can't do it", doubt=0.9)
    assert "5K" not in sarvam.prompts[-1]
    say(asha, sarvam, "my back is killing me", unwell=0.95)
    assert "5K" not in sarvam.prompts[-1] and "New Year" not in sarvam.prompts[-1]


def test_a_finished_mission_gives_the_promise_its_credit(asha, sarvam, clock):
    promise(asha, sarvam)
    train(asha, clock)
    asha.post("/api/v1/companion/victory")
    assert "Today moved that promise forward" in sarvam.prompts[-1]


# The report


def test_the_report_counts_real_days(asha, sarvam, clock):
    promise(asha, sarvam)
    train(asha, clock)
    clock(MONDAY + timedelta(days=4))
    excuse(asha, sarvam, "no time", "no_time")
    sarvam.lines = ["You trained once and skipped 2 days. Keep your word."]
    body = report(asha)
    prompt = sarvam.prompts[-1]
    assert sarvam.models[-1] == REPORT_MODEL
    assert "In the last 5 days they trained on 1: Monday." in prompt
    assert "They skipped 2 planned days: Tuesday, Thursday." in prompt
    assert "Their favourite excuse was having no time." in prompt
    assert body["reply"]["text"] == "You trained once and skipped 2 days. Keep your word."
    assert body["steps"]["steps"][0]["model"] == REPORT_MODEL
    assert board(asha)["promise"]["trained"] == 1 and board(asha)["promise"]["missed"] == 2


def test_a_day_of_rest_is_not_a_skipped_day(asha, sarvam, clock):
    promise(asha, sarvam)
    clock(MONDAY + timedelta(days=1))
    say(asha, sarvam, "I have a fever", unwell=0.95)
    assert asha.post(f"{PROMISE}/report").status_code == 409
    clock(MONDAY + timedelta(days=2))
    assert board(asha)["promise"]["missed"] == 0
    report(asha)
    assert "have not skipped a single planned day" in sarvam.prompts[-1]


def test_the_same_week_is_written_once(asha, sarvam):
    promise(asha, sarvam)
    first = report(asha)
    written = len(sarvam.models)
    again = report(asha)
    assert first["reply"]["text"] == again["reply"]["text"] and len(sarvam.models) == written


def test_a_report_with_an_invented_number_is_not_used(asha, sarvam):
    promise(asha, sarvam)
    sarvam.lines = ["You trained 99 days."]
    assert "message" in report(asha)["error"]
    sarvam.lines = ["You trained 99 days.", "You promised me on 7 December."]
    assert report(asha)["reply"]["text"] == "You promised me on 7 December."


def test_a_report_needs_a_promise(asha):
    assert asha.post(f"{PROMISE}/report").status_code == 409


# The Sarvam client


def test_dictate_gets_its_own_name_for_odia():
    sent = {}

    def transcribe(**request):
        sent.update(request)
        return SimpleNamespace(text=" ok ", output=None)

    sarvam = Sarvam("key")
    sarvam._client = SimpleNamespace(dictate=SimpleNamespace(transcribe=transcribe))
    assert sarvam.dictate(b"", "audio/webm", LANGUAGES["odia"], "rules") == ("ok", "")
    assert sent["language_code"] == "or-IN"


@pytest.mark.parametrize("ending", ["completed", "failed"])
def test_a_page_is_read_as_a_job(monkeypatch, ending):
    statuses = iter(["queued", "running", ending])
    monkeypatch.setattr(sarvam_module.time, "sleep", lambda _: None)
    sarvam = Sarvam("key")
    sarvam._client = SimpleNamespace(
        doc_ai=SimpleNamespace(
            extract=lambda **_: SimpleNamespace(job_id="job"),
            get_status=lambda job_id: SimpleNamespace(status=next(statuses)),
            get_results=lambda job_id: SimpleNamespace(result={"resolutions": []}),
        )
    )
    if ending == "failed":
        with pytest.raises(SarvamError):
            sarvam.read_page(b"", "image/jpeg", {})
    else:
        assert sarvam.read_page(b"", "image/jpeg", {}) == {"resolutions": []}


@pytest.mark.parametrize(
    ("line", "language", "good"),
    [
        ("కేవలం 21 minutes, అంతే!", "telugu", True),
        ("అది కూడా Всего 21 minutes", "telugu", False),
        ("ఈ వారంైనా", "telugu", False),
        ("ఈ వారమైనా", "telugu", True),
        ("सिर्फ़ दो दिन।", "hinglish", True),
        ("ਸਿਰਫ਼ ਦੋ ਦਿਨ", "punjabi", True),
        ("Shoes on. Now!", "english", True),
    ],
)
def test_broken_writing_is_caught(line, language, good):
    assert well_formed(line, LANGUAGES[language]) is good


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_prewritten_line_is_well_formed(language):
    for pack in load_packs().values():
        for line in pack.mentor.examples[language]:
            assert well_formed(line, LANGUAGES[language]), line
