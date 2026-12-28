"""Recovery: the check-in, sleep from the phone, the rules, lighter workouts and the way back."""

from datetime import date, timedelta

import pytest

from levelup import comeback, gym, recovery
from levelup.planned import Planned
from levelup.recovery import Day
from tests.conftest import MONDAY
from tests.test_gym import day_of, interview, lift
from tests.test_gym import overview as gym_page
from tests.test_rpg import SETTINGS, train
from tests.test_steps import link

DAY = timedelta(days=1)
FIRST = date(2026, 12, 1)


def check_in(client, fatigue=2, sleep=480, **sore):
    body = {"fatigue": fatigue, "sleep_minutes": sleep, "sore": sore}
    answer = client.put("/api/v1/recovery", json=body)
    assert answer.status_code == 200, answer.text
    return answer.json()


def look(client):
    return client.get("/api/v1/recovery").json()


def dashboard(client):
    return client.get("/api/v1/dashboard").json()


def sleep_from(client, key, *nights):
    rows = [{"day": day.date().isoformat(), "minutes": minutes} for day, minutes in nights]
    return client.post("/api/v1/phone/steps", json={"nights": rows}, headers=key)


def book(*days):
    return [Day(FIRST + n * DAY, **day) for n, day in enumerate(days)]


# The rules


@pytest.mark.parametrize(
    ("today", "points", "advice"),
    [
        ({"fatigue": 1, "sleep": 480}, 100, "ready"),
        ({"fatigue": 2}, 100, "ready"),  # not knowing how long is no reason to lose points
        ({"fatigue": 3, "sleep": 400}, 80, "ready"),
        ({"fatigue": 3, "sleep": 330}, 68, "easy"),
        ({"fatigue": 4, "sleep": 290}, 35, "rest"),
        ({"fatigue": 5}, 55, "easy"),
        ({"fatigue": 5, "sore": {"legs": 2}}, 43, "rest"),
        ({"fatigue": 5, "sleep": 60, "sore": dict.fromkeys(gym.MUSCLES, 2)}, 5, "rest"),
    ],
)
def test_the_score_is_a_plain_sum(today, points, advice):
    week = book(*[{}] * 6, today)
    assert recovery.score(week) == points and recovery.advice_for(points) == advice
    assert points == max(5, 100 - sum(cost["points"] for cost in recovery.costs(week)))


def test_a_hard_yesterday_and_a_week_without_a_break_cost_points():
    week = book({}, {}, {}, *[{"effort": 3}] * 2, {"effort": 5}, {"fatigue": 1})
    assert [(c["reason"], c["points"]) for c in recovery.costs(week)] == [
        ("hard", 15),
        ("no_break", 8),
    ]


def test_patterns_need_enough_days():
    short = {"sleep": 350, "fatigue": 4}
    assert recovery.patterns(book(*[{}] * 12, short, short)) == []
    kinds = {p["kind"] for p in recovery.patterns(book(*[{}] * 11, short, short, short))}
    assert kinds == {"short_nights", "tired_days"}
    sore = {"fatigue": 2, "sore": {"legs": 1}, "effort": 4}
    found = {p["kind"]: p for p in recovery.patterns(book(*[{}] * 8, *[sore] * 6))}
    assert set(found) == {"no_rest_day", "all_hard", "always_sore"}
    assert found["always_sore"]["muscle"] == "legs"
    good, bad = {"sleep": 480, "fatigue": 1}, {"sleep": 300, "fatigue": 3}
    linked = recovery.patterns(book(*[{}] * 5, good, good, good, bad, *[{}] * 2, bad, bad, {}))
    assert {"kind": "sleep_helps", "bad": 3.0, "good": 1.0} in linked


# The check-in


def test_nothing_is_claimed_before_a_check_in(asha):
    seen = look(asha)
    assert seen["score"] is None and seen["advice"] is None and not seen["checked"]
    assert dashboard(asha)["recovery"] == {"score": None, "advice": None, "resting": False}
    assert asha.post("/api/v1/recovery/mission").status_code == 409
    assert asha.post("/api/v1/companion/recovery").status_code == 409


def test_a_check_in_is_kept_corrected_and_deleted(asha):
    assert check_in(asha, fatigue=4, sleep=290, legs=2)["advice"] == "rest"
    seen = check_in(asha, fatigue=1, sleep=None)
    assert seen["score"] == 100 and seen["today"]["sleep"] is None and seen["today"]["sore"] == {}
    seen = asha.delete("/api/v1/recovery").json()
    assert not seen["checked"] and all(day["score"] is None for day in seen["days"])


@pytest.mark.parametrize(
    "bad",
    [
        {"fatigue": 0},
        {"fatigue": 6},
        {"fatigue": 2, "sleep_minutes": 1000},
        {"fatigue": 2, "sore": {"hair": 1}},
        {"fatigue": 2, "sore": {"legs": 3}},
        {"fatigue": 2, "day": "2026-12-01"},
    ],
)
def test_impossible_answers_are_refused(asha, bad):
    assert asha.put("/api/v1/recovery", json=bad).status_code == 422


def test_checking_in_earns_nothing(asha):
    before = dashboard(asha)["progress"]["xp"]
    check_in(asha)
    assert dashboard(asha)["progress"]["xp"] == before


def test_the_phone_sends_sleep_and_the_player_can_correct_it(asha):
    key = link(asha)
    nights = (MONDAY, 390), (MONDAY - DAY, 500), (MONDAY - 9 * DAY, 480), (MONDAY + DAY, 480)
    assert sleep_from(asha, key, *nights).status_code == 200
    seen = look(asha)
    assert seen["today"] == {"sleep": 390, "from_phone": True, "fatigue": None, "sore": {}}
    assert seen["nights"] == 2 and seen["average_sleep"] == 445 and seen["phone_sleep"]
    assert check_in(asha, sleep=None)["today"]["sleep"] == 390
    corrected = check_in(asha, sleep=450)["today"]
    assert corrected["sleep"] == 450 and not corrected["from_phone"]


def test_an_older_app_can_still_send_steps(asha):
    answer = asha.post("/api/v1/phone/steps", json={"days": []}, headers=link(asha))
    assert answer.status_code == 200


# The workouts follow


def test_the_gym_gets_lighter_with_low_recovery(asha, clock):
    interview(asha)
    lift(asha, clock, MONDAY)
    clock(MONDAY + 7 * DAY)
    usual = day_of(gym_page(asha))
    check_in(asha, fatigue=4, sleep=400)
    easy = day_of(gym_page(asha))
    assert gym_page(asha)["recovery"]["advice"] == "easy"
    for before, after in zip(usual, easy, strict=True):
        assert after["sets"] == max(2, before["sets"] - 1) and after["why"] == "easy"
        assert after["weight"] <= before["weight"]
    check_in(asha, fatigue=5, sleep=280)
    gentle = day_of(gym_page(asha))
    assert all(e["sets"] == 2 for e in gentle)
    heavy = [(a["weight"], b["weight"]) for a, b in zip(easy, gentle, strict=True) if a["weight"]]
    assert heavy and all(after <= before for before, after in heavy)
    # What was planned is also what gets started.
    begun = asha.post("/api/v1/workouts", json={"day": "push"}).json()["open"]
    assert [e["sets"] for e in begun["exercises"]] == [2] * len(begun["exercises"])


def test_a_very_sore_muscle_lets_another_day_go_first(asha):
    interview(asha)
    page = gym_page(asha)
    assert page["days"][page["next"]]["key"] == "push"
    check_in(asha, fatigue=1, chest=2)
    page = gym_page(asha)
    assert page["days"][page["next"]]["key"] == "pull"
    chest = [e for e in day_of(page) if e["muscle"] == "chest"]
    assert chest and all(e["sets"] == 2 and e["why"] == "sore" for e in chest)
    check_in(asha, fatigue=1, chest=1)
    page = gym_page(asha)
    assert page["days"][page["next"]]["key"] == "push"


def test_todays_mission_can_be_halved_and_brought_back(asha):
    full = dashboard(asha)["mission"]
    check_in(asha, fatigue=1)
    assert asha.post("/api/v1/recovery/mission").status_code == 409  # no need for it
    check_in(asha, fatigue=4)
    lighter = asha.post("/api/v1/recovery/mission").json()["mission"]
    assert lighter["twists"] == ["easy"] and len(lighter["timeline"]) < len(full["timeline"])
    again = asha.post("/api/v1/recovery/mission").json()["mission"]
    assert again["timeline"] == lighter["timeline"]
    restored = asha.post(f"/api/v1/missions/{full['id']}/restore").json()["mission"]
    assert restored["timeline"] == full["timeline"] and restored["twists"] == []


# The mentor


def test_low_recovery_is_never_roasted_and_the_numbers_stay_private(asha, sarvam):
    interview(asha)
    check_in(asha, fatigue=5, sleep=250, back=2)
    for path in ("recovery", "gym"):
        assert asha.post(f"/api/v1/companion/{path}").status_code == 200
        prompt = sarvam.prompts[-1]
        assert "Do not roast" in prompt and "recovery is low" in prompt
        assert "250" not in prompt and "sore" not in prompt.lower().replace("ignore", "")


def test_a_good_night_leaves_no_excuse(asha, sarvam):
    check_in(asha, fatigue=1)
    asha.post("/api/v1/companion/recovery")
    assert "well recovered" in sarvam.prompts[-1]


# The way back


@pytest.mark.parametrize(
    ("away", "planned", "due"),
    [
        (3, {0, 1, 2, 3, 4, 5, 6}, False),
        (4, {0, 1, 2, 3, 4, 5, 6}, True),
        (6, {0, 3}, False),  # Monday to Sunday with only Thursday missed
        (8, {0, 3}, True),
        (5, {0}, False),
        (8, {0}, True),
    ],
)
def test_a_break_is_measured_against_the_players_own_week(away, planned, due):
    monday = MONDAY.date()
    player = Planned()
    player.training_days, player.earlier_days = planned, []
    assert comeback.is_break(monday, monday + away * DAY, player) is due


def test_the_welcome_shows_what_is_still_theirs_and_opens_once(asha, clock):
    asha.put("/api/v1/players/me", json=SETTINGS | {"session_minutes": 20})
    interview(asha)
    train(asha, clock)
    lift(asha, clock, MONDAY + DAY)
    xp = dashboard(asha)["progress"]["xp"]
    clock(MONDAY + 12 * DAY)
    body = dashboard(asha)
    assert body["comeback"]["welcome"] and body["progress"]["xp"] == xp
    story = asha.get("/api/v1/comeback").json()
    assert story["missions"] == 1 and story["workouts"] == 1 and story["badges"] >= 1
    assert story["last_day"] == "2026-12-08"
    assert story["plan"] == sorted(story["plan"]) and story["plan"][-1] == 20
    assert not asha.post("/api/v1/comeback/seen").json()["comeback"]["welcome"]
    assert not dashboard(asha)["comeback"]["welcome"]


def test_gym_workouts_count_towards_the_way_back_and_start_lighter(asha, clock):
    interview(asha)
    train(asha, clock)
    back = MONDAY + 10 * DAY
    clock(back)
    assert dashboard(asha)["comeback"]["done"] == 0
    assert {e["why"] for e in day_of(gym_page(asha))} == {"back"}
    lift(asha, clock, back)
    clock(back + timedelta(hours=2))
    assert dashboard(asha)["comeback"]["done"] == 1
