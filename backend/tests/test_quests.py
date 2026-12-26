"""The Quest Board: what is on it, paying once, stars and the effects they unlock."""

from datetime import timedelta

import pytest

from levelup import quests
from levelup.db import get_pool
from tests.conftest import MONDAY
from tests.test_gym import interview, lift
from tests.test_rpg import SETTINGS, train
from tests.test_steps import aim, link, send, walk

DAY = timedelta(days=1)
HOUR = timedelta(hours=1)


def board(client):
    answer = client.get("/api/v1/quests")
    assert answer.status_code == 200, answer.text
    return answer.json()


def quest(client, kind):
    return next((q for q in board(client)["quests"] if q["kind"] == kind), None)


def paid(like):
    with get_pool().connection() as connection:
        rows = connection.execute(
            "select reason, amount from bonus_xp where reason like %s order by reason", [like]
        ).fetchall()
    return [(row["reason"], row["amount"]) for row in rows]


def give_stars(number):
    with get_pool().connection() as connection:
        connection.execute(
            "insert into bonus_xp (player_id, reason, amount) "
            "select id, 'day-2026-11-' || to_char(n, 'FM00') || '-train', 1 "
            "from players, generate_series(1, %s) n",
            [number],
        )


def test_a_new_board_is_personal_and_claims_nothing(asha):
    seen = board(asha)
    assert {q["period"] for q in seen["quests"]} == {"day", "week", "month"}
    assert all(q["done"] == 0 and not q["complete"] and q["title"] for q in seen["quests"])
    assert seen["stars"] == 0 and seen["won"] == [] and seen["effect"] == "none"
    kinds = {q["kind"] for q in seen["quests"]}
    assert not kinds & {"week_gym", "month_gym", "day_steps", "week_steps"}  # nothing to do them
    interview(asha)
    aim(asha)
    kinds = {q["kind"] for q in board(asha)["quests"]}
    assert {"week_gym", "week_sets", "month_gym", "day_steps", "week_steps"} <= kinds


def test_a_quest_pays_once_however_often_the_board_is_opened(asha, clock):
    train(asha, clock)
    for _ in range(3):
        seen = board(asha)
    assert paid("day-%-train") == [("day-2026-12-07-train", 15)]
    assert quest(asha, "day_train")["complete"]
    assert seen["stars"] == len(paid("%-%")) - len(paid("boss%")) - len(paid("journey%"))
    # A second workout on the same day changes nothing for a quest that was won.
    interview(asha)
    lift(asha, clock, MONDAY + 3 * HOUR)
    board(asha)
    assert paid("day-%-train") == [("day-2026-12-07-train", 15)]


def test_a_skipped_half_does_not_count(asha, clock):
    train(asha, clock, share=0.2)
    assert quest(asha, "day_train")["done"] == 0


def test_the_second_daily_quest_takes_turns(asha, sarvam, clock):
    found = {}
    for n in range(3):
        clock(MONDAY + n * DAY)
        kinds = [q["kind"] for q in board(asha)["quests"] if q["period"] == "day"]
        assert kinds[0] == "day_train" and kinds[-1] == "day_walk"
        found[kinds[1]] = MONDAY + n * DAY
    assert set(found) == {"day_whole", "day_early", "day_proud"}
    clock(found["day_whole"])
    train(asha, clock)
    assert quest(asha, "day_whole")["complete"]


def test_the_gym_week_follows_the_plan_and_the_level(asha, clock):
    asha.put("/api/v1/players/me", json=SETTINGS | {"fitness_level": "regular"})
    interview(asha)
    week = quest(asha, "week_gym")
    assert week["target"] == 4 and week["xp"] == 80
    for n in range(4):
        lift(asha, clock, MONDAY + n * DAY, day=("push", "pull", "legs")[n % 3])
    assert quest(asha, "week_gym")["complete"] and paid("week-%-gym") == [("week-2026-50-gym", 80)]
    # The target cannot take back what was won.
    asha.put("/api/v1/players/me", json=SETTINGS | {"fitness_level": "advanced"})
    assert quest(asha, "week_gym")["complete"]


def test_a_record_counts_in_a_record_week_and_only_with_something_to_beat(asha, clock):
    interview(asha)
    assert quest(asha, "week_record") is None
    lift(asha, clock, MONDAY, weight=20)
    clock(MONDAY + 7 * DAY)
    assert quest(asha, "week_record")["done"] == 0
    lift(asha, clock, MONDAY + 7 * DAY, weight=30)
    assert quest(asha, "week_record")["complete"]
    assert len(paid("week-%-record")) == 1


def test_walking_quests_share_the_rewards_that_steps_already_pay(asha, clock):
    clock(MONDAY + 8 * HOUR)
    aim(asha)
    send(asha, link(asha), (MONDAY, 6000))
    walk(asha, clock, MONDAY + 9 * HOUR, 900)
    board(asha)
    assert quest(asha, "day_steps")["complete"] and quest(asha, "day_walk")["complete"]
    assert paid("steps-%") == [("steps-2026-12-07", 20)]
    assert paid("walk-%") == [("walk-2026-12-07", 15)]


def test_a_rest_day_asks_for_nothing(asha):
    asha.post("/api/v1/rest")
    seen = board(asha)
    assert seen["resting"] and not [q for q in seen["quests"] if q["period"] == "day"]
    assert asha.post("/api/v1/companion/quests").status_code == 409


def test_a_win_is_shown_until_it_was_seen(asha, clock):
    train(asha, clock)
    won = asha.get("/api/v1/dashboard").json()["quests"]["won"]
    assert {"title": "Morning Drill", "xp": 15} in won
    after = asha.post("/api/v1/quests/seen").json()["quests"]
    assert after["won"] == [] and after["stars"] == len(won)


def test_effects_need_their_stars(asha):
    wear = {"effect": "fireflies"}
    assert asha.put("/api/v1/quests/effect", json=wear).status_code == 409
    give_stars(5)
    assert asha.get("/api/v1/dashboard").json()["quests"]["unlocked"] == ["Fireflies"]
    assert asha.put("/api/v1/quests/effect", json=wear).json()["quests"]["effect"] == "fireflies"
    assert asha.put("/api/v1/quests/effect", json={"effect": "aurora"}).status_code == 409
    assert asha.put("/api/v1/quests/effect", json={"effect": "gold"}).status_code == 422
    off = asha.put("/api/v1/quests/effect", json={"effect": "none"}).json()
    assert off["quests"]["effect"] == "none"


def test_twenty_five_quests_earn_the_badge(asha, clock):
    give_stars(quests.MANY_QUESTS - 1)
    train(asha, clock)
    body = asha.get("/api/v1/dashboard").json()
    assert next(b for b in body["badges"] if b["key"] == "quests")["earned_on"]


@pytest.mark.parametrize(
    ("reason", "kind"),
    [
        ("day-2026-12-07-train", "day_train"),
        ("week-2026-50-days", "week_days"),
        ("month-2026-12-minutes", "month_minutes"),
        ("steps-2026-12-07", "day_steps"),
        ("walk-2026-12-07", "day_walk"),
        ("stepweek-2026-12-07", "week_steps"),
    ],
)
def test_every_paid_reason_has_a_title(reason, kind):
    assert quests.kind_of(reason) == kind


def test_the_mentor_roasts_an_untouched_board(asha, sarvam, clock):
    asha.post("/api/v1/companion/quests")
    assert "Roast the untouched board" in sarvam.prompts[-1]
    train(asha, clock)
    asha.post("/api/v1/companion/quests")
    assert "Quests won this week" in sarvam.prompts[-1] or "every quest" in sarvam.prompts[-1]
