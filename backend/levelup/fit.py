"""Makes the next mission harder or easier, from how hard the last one felt.

Every mission sits on a rung: how long each round is, how long the rest is and which exercises it
may use. A rating moves the next one up or down. The minutes and the XP never change.
Strength and stamina share one ladder. Stretching has its own, because a stretch that felt easy
says nothing about push-ups.
"""

from dataclasses import dataclass

from levelup import missions
from levelup.missions import Level, Rung

EASY = 2
TOO_HARD = 5
STEPS = {1: 2, 2: 1, 3: 0, 4: 0, 5: -1}
"""Rungs to move for each rating. "Hard" is how training should feel, so it stays."""
SHORTER = {"easy", "no_time"}
"""Changes that leave out rounds. Such a mission says nothing about the full one."""


@dataclass(frozen=True)
class Last:
    """The last finished mission of the same kind."""

    rung: int
    effort: int
    eased: bool
    full: bool
    hurt: bool


def ladder(stretch: bool) -> tuple[Rung, ...]:
    return missions.STRETCH_LADDER if stretch else missions.LADDER


def usual(level: Level, stretch: bool) -> int:
    return missions.USUAL_STRETCH if stretch else missions.USUAL[level]


def next_rung(last: Last | None, start: int, own: int, top: int, returning: bool) -> int:
    """`start` is where today would begin without a rating, and `own` where their level begins."""
    if last is None:
        return start
    rung = last.rung
    if last.effort == TOO_HARD or (last.full and not last.hurt):
        rung += STEPS[last.effort]
    if last.eased and last.effort <= EASY and not last.hurt:
        rung = max(rung, start)
    # On a way back and in the first days, a good rating never leads past what is planned for them.
    most = start if returning else own if start < own else top
    return max(0, min(rung, most))


def last_mission(connection, player_id, before, stretch: bool, own: int) -> Last | None:
    row = connection.execute(
        """
        select rung, effort, eased, hurt, earned_point and not twists && %s::text[] as full
        from missions
        where player_id = %s and for_date < %s and completed_at is not null and own_rung = %s
          and (category = 'mobility' and journey_day is null) = %s
        order by for_date desc limit 1
        """,
        [sorted(SHORTER), player_id, before, own, stretch],
    ).fetchone()
    return Last(**row) if row else None


def story(connection, player_id, mission: dict) -> dict:
    """For the screen: why today is different, and what today's rating does to the next one."""
    none = {"why": None, "next": None}
    if mission["rung"] is None:
        return none
    stretch = mission["category"] == "mobility" and mission["journey_day"] is None
    rungs, rung = ladder(stretch), mission["rung"]
    told = {"stretch": stretch, "work": rungs[rung].work, "rest": rungs[rung].rest}
    if mission["completed_at"]:
        full = mission["earned_point"] and not SHORTER.intersection(mission["twists"])
        harder = mission["effort"] <= EASY and full and not mission["hurt"]
        if mission["effort"] == TOO_HARD and rung > 0:
            return {**none, **told, "next": "easier"}
        if harder and mission["comeback_on"] is None and rung < len(rungs) - 1:
            return {**none, **told, "next": "harder"}
        return none
    last = last_mission(connection, player_id, mission["for_date"], stretch, mission["own_rung"])
    if last and last.effort <= EASY and rung > last.rung:
        return {**none, **told, "why": "easy"}
    if last and last.effort == TOO_HARD and rung < last.rung:
        return {**none, **told, "why": "hard"}
    return none
