"""XP and ranks. Fixed rules: the mentor can talk about them but never change them."""

BASE_XP = 40
XP_PER_MINUTE = 2
DAYS_IN_A_STEADY_WEEK = 3

# (XP, steady weeks) needed for each of a universe's five ranks. Weeks stop anyone rushing.
RANKS = [(0, 0), (300, 0), (1200, 3), (3500, 8), (8000, 16)]


def mission_xp(active_seconds: int, planned_seconds: int) -> int:
    """Finishing part of a mission earns that part of its XP."""
    full = BASE_XP + XP_PER_MINUTE * planned_seconds / 60
    return round(full * active_seconds / planned_seconds)


def rank(xp: int, steady_weeks: int, names: list[str]) -> dict:
    tier = max(
        i
        for i, (need_xp, need_weeks) in enumerate(RANKS)
        if xp >= need_xp and steady_weeks >= need_weeks
    )
    following = None
    if tier + 1 < len(RANKS):
        need_xp, need_weeks = RANKS[tier + 1]
        following = {"name": names[tier + 1], "xp": need_xp, "steady_weeks": need_weeks}
    return {"tier": tier + 1, "rank": names[tier], "next_rank": following}
