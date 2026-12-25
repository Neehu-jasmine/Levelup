"""Steps: goals, typed numbers, walks, the Android app, rewards and the mentor's opinion."""

from datetime import timedelta

import pytest

from levelup import players, steps
from levelup.db import get_pool
from tests.conftest import ASHA, MONDAY

DAY = timedelta(days=1)
HOUR = timedelta(hours=1)


def look(client):
    return client.get("/api/v1/steps").json()


def dashboard(client):
    return client.get("/api/v1/dashboard").json()


def xp(client):
    return dashboard(client)["progress"]["xp"]


def aim(client, goal=5000):
    response = client.put("/api/v1/steps/goal", json={"goal": goal})
    assert response.status_code == 200
    return response.json()


def link(client):
    code = client.post("/api/v1/steps/code").json()["code"]
    answer = client.post("/api/v1/phone/link", json={"code": code})
    assert answer.status_code == 200
    return {"Authorization": f"Bearer {answer.json()['token']}"}


def send(client, key, *days, **more):
    """Each day is (date, count) or (date, count, typed)."""
    rows = [
        {"day": day.date().isoformat(), "count": count, "typed": typed[0] if typed else 0}
        for day, count, *typed in days
    ]
    return client.post("/api/v1/phone/steps", json={"days": rows, **more}, headers=key)


def walk(client, clock, start, count, minutes=10):
    clock(start)
    walk_id = client.post("/api/v1/steps/walk").json()["id"]
    clock(start + timedelta(minutes=minutes))
    return client.post(f"/api/v1/steps/walk/{walk_id}", json={"count": count})


def test_a_new_player_has_no_goal_and_no_invented_steps(asha):
    seen = look(asha)
    assert seen["goal"] == seen["count"] == seen["streak"] == 0 and seen["phone"] is None
    assert seen["suggested"] == steps.GENTLE  # Asha protects a knee.
    assert dashboard(asha)["steps"] == {"count": 0, "goal": 0, "met": False, "paused": False}


@pytest.mark.parametrize("goal", [0, 1999, 30_001, "many"])
def test_goals_stay_reasonable(asha, goal):
    assert asha.put("/api/v1/steps/goal", json={"goal": goal}).status_code == 422


def test_the_phone_pays_for_a_goal_once(asha, clock):
    clock(MONDAY + 8 * HOUR)
    aim(asha)
    key, before = link(asha), xp(asha)
    first = send(asha, key, (MONDAY, 5200)).json()
    assert first["met"] and first["refused"] == [] and xp(asha) == before + steps.GOAL_XP
    send(asha, key, (MONDAY, 5200))
    send(asha, key, (MONDAY, 6100))
    seen = look(asha)
    assert xp(asha) == before + steps.GOAL_XP and seen["count"] == 6100
    assert seen["km"] == 4.4 and seen["kcal"] == 244 and seen["phone"]["last_sync"]


def test_typed_steps_are_shown_but_earn_nothing(asha, clock):
    clock(MONDAY + 8 * HOUR)
    aim(asha)
    before = xp(asha)
    seen = asha.put("/api/v1/steps/typed", json={"count": 9000}).json()
    assert seen["count"] == 9000 and seen["typed"] and not seen["met"] and seen["week"]["done"] == 0
    assert xp(asha) == before


def test_steps_typed_into_a_health_app_earn_nothing_either(asha, clock):
    clock(MONDAY + 8 * HOUR)
    aim(asha)
    key, before = link(asha), xp(asha)
    send(asha, key, (MONDAY, 1000, 8000))
    seen = look(asha)
    assert seen["count"] == 9000 and not seen["met"] and xp(asha) == before


def test_impossible_days_are_refused(asha, clock):
    clock(MONDAY - 10 * HOUR)  # Half past one at night in India.
    key = link(asha)
    answer = send(
        asha, key, (MONDAY, 59_000), (MONDAY + DAY, 100), (MONDAY - 9 * DAY, 100),
        (MONDAY - DAY, 61_000), (MONDAY - 2 * DAY, 4000),
    ).json()  # fmt: skip
    assert len(answer["refused"]) == 4
    assert [day["count"] for day in look(asha)["days"] if day["count"]] == [4000]
    assert asha.put("/api/v1/steps/typed", json={"count": 59_000}).status_code == 422


def test_a_lower_goal_waits_for_tomorrow(asha, clock):
    aim(asha, 9000)
    seen = aim(asha, 3000)
    assert seen["goal"] == 9000 and seen["goal_tomorrow"] == 3000
    assert aim(asha, 10_000)["goal"] == 10_000 and look(asha)["goal_tomorrow"] is None
    aim(asha, 3000)
    clock(MONDAY + DAY)
    assert look(asha)["goal"] == 3000


def test_streaks_survive_rest_and_end_with_a_missed_day(asha, clock):
    aim(asha)
    key = link(asha)
    for n in range(2):
        clock(MONDAY + n * DAY + 6 * HOUR)
        send(asha, key, (MONDAY + n * DAY, 5000))
    clock(MONDAY + 2 * DAY + 6 * HOUR)
    asha.post("/api/v1/rest")
    assert look(asha)["streak"] == 2
    clock(MONDAY + 3 * DAY + 6 * HOUR)
    send(asha, key, (MONDAY + 3 * DAY, 5000))
    assert look(asha)["streak"] == 3
    clock(MONDAY + 5 * DAY + 6 * HOUR)
    assert look(asha)["streak"] == 0 and look(asha)["best_streak"] == 3
    # The phone was offline yesterday and catches up.
    send(asha, key, (MONDAY + 4 * DAY, 5000))
    assert look(asha)["streak"] == 4


def test_a_rest_day_pays_nothing_and_asks_for_nothing(asha, clock):
    clock(MONDAY + 8 * HOUR)
    aim(asha)
    key = link(asha)
    asha.post("/api/v1/rest")
    before = xp(asha)
    send(asha, key, (MONDAY, 5500))
    assert dashboard(asha)["steps"]["paused"] and xp(asha) == before
    assert asha.post("/api/v1/companion/steps").status_code == 409


def test_the_week_needs_five_good_days_and_rest_lowers_it(asha, clock):
    aim(asha)
    assert look(asha)["week"]["target"] == 25_000
    key = link(asha)
    for n in range(4):
        clock(MONDAY + n * DAY + 6 * HOUR)
        send(asha, key, (MONDAY + n * DAY, 5000))
    assert not look(asha)["week"]["complete"]
    clock(MONDAY + 4 * DAY + 6 * HOUR)
    before = xp(asha)
    send(asha, key, (MONDAY + 4 * DAY, 5000))
    assert look(asha)["week"]["complete"] and xp(asha) >= before + steps.WEEK_XP + steps.GOAL_XP


def test_a_walk_pays_once_a_day_and_hits_the_boss(asha, clock):
    aim(asha)
    need = look(asha)["walk"]["target"]
    before = xp(asha)
    seen = walk(asha, clock, MONDAY + HOUR, need).json()
    assert seen["count"] == need and seen["walk"]["done"] == need
    assert xp(asha) == before + steps.WALK_XP
    seen = walk(asha, clock, MONDAY + 2 * HOUR, need).json()
    assert seen["count"] == 2 * need and xp(asha) == before + steps.WALK_XP
    assert [hit["kind"] for hit in dashboard(asha)["boss"]["hits"]] == ["walk"]


def test_shaking_the_phone_too_fast_is_not_a_walk(asha, clock):
    assert walk(asha, clock, MONDAY + HOUR, 2000, minutes=2).status_code == 409
    assert look(asha)["count"] == 0


def test_a_walk_ends_once(asha, clock):
    clock(MONDAY)
    walk_id = asha.post("/api/v1/steps/walk").json()["id"]
    clock(MONDAY + HOUR)
    assert asha.post(f"/api/v1/steps/walk/{walk_id}", json={"count": 100}).status_code == 200
    assert asha.post(f"/api/v1/steps/walk/{walk_id}", json={"count": 100}).status_code == 409


def test_the_biggest_source_counts_not_the_sum(asha, clock):
    aim(asha)
    key = link(asha)
    walk(asha, clock, MONDAY + HOUR, 900)
    send(asha, key, (MONDAY, 1500))
    assert look(asha)["count"] == 1500


def test_a_code_works_once_and_expires(asha, clock):
    clock(MONDAY)
    code = asha.post("/api/v1/steps/code").json()["code"]
    assert asha.post("/api/v1/phone/link", json={"code": code.lower()}).status_code == 200
    assert asha.post("/api/v1/phone/link", json={"code": code}).status_code == 404
    code = asha.post("/api/v1/steps/code").json()["code"]
    clock(MONDAY + HOUR)
    assert asha.post("/api/v1/phone/link", json={"code": code}).status_code == 404


def test_the_phone_key_only_sends_steps_and_can_be_taken_back(asha):
    key = link(asha)
    assert asha.post("/api/v1/phone/steps", json={"days": []}).status_code in (401, 403)
    asha.delete("/api/v1/steps/phone")
    assert send(asha, key, (MONDAY, 10)).status_code == 401
    assert look(asha)["phone"] is None


def test_a_missing_permission_is_shown_and_clears_later(asha):
    key = link(asha)
    send(asha, key, problem="permission")
    assert look(asha)["phone"]["problem"] == "permission" and not look(asha)["phone"]["last_sync"]
    send(asha, key, (MONDAY, 10))
    assert look(asha)["phone"]["problem"] is None
    assert send(asha, key, problem="<b>").status_code == 422


def test_seven_goals_earn_the_badge(asha, clock):
    aim(asha)
    key = link(asha)
    for n in range(7):
        clock(MONDAY + n * DAY + 6 * HOUR)
        send(asha, key, (MONDAY + n * DAY, 5000))
    earned = {badge["key"] for badge in dashboard(asha)["badges"] if badge["earned_on"]}
    assert "steps" in earned


def test_forgetting_steps_removes_everything_but_the_xp(asha, clock):
    clock(MONDAY + 8 * HOUR)
    aim(asha)
    key = link(asha)
    send(asha, key, (MONDAY, 5000))
    before = xp(asha)
    seen = asha.delete("/api/v1/steps").json()
    assert seen["goal"] == seen["count"] == 0 and seen["phone"] is None and xp(asha) == before
    # The same day cannot be paid for again.
    aim(asha)
    send(asha, link(asha), (MONDAY, 5000))
    assert xp(asha) == before


@pytest.mark.parametrize(
    ("hours", "count", "mood"),
    [(0, 300, "early"), (8, 1000, "low"), (8, 3000, "close"), (8, 5000, "done")],
)
def test_the_mentor_reads_the_day(asha, clock, hours, count, mood):
    clock(MONDAY + hours * HOUR)
    aim(asha)
    send(asha, link(asha), (MONDAY, count))
    with get_pool().connection() as connection:
        row = connection.execute("select id from players").fetchone()
        player = players.by_id(connection, row["id"])
        found, facts = steps.opinion(connection, player, players.now())
    assert found == f"steps_{mood}" and str(count) in facts


def test_the_mentor_teases_typed_steps_and_needs_a_goal(asha, clock, sarvam):
    clock(MONDAY + 8 * HOUR)
    assert asha.post("/api/v1/companion/steps").status_code == 409
    aim(asha)
    asha.put("/api/v1/steps/typed", json={"count": 9000})
    assert asha.post("/api/v1/companion/steps").status_code == 200
    assert (
        "no sensor saw it" in sarvam.prompts[-1] and "Never call them a liar" in sarvam.prompts[-1]
    )


def test_healthy_players_get_a_goal_for_their_level(client):
    client.post("/api/v1/players", json=ASHA | {"limits": [], "fitness_level": "regular"})
    assert look(client)["suggested"] == 7500
