"""Which days a player planned to train, also before they last changed their training days."""

from datetime import date

from psycopg import Connection
from pydantic import BaseModel

EARLIER = """
  (select coalesce(jsonb_agg(jsonb_build_object('until', until_day, 'days', days)
    order by until_day), '[]') from earlier_training_days where player_id = players.id)
  as earlier_days
"""
"""A column for any query on players."""


class Earlier(BaseModel):
    until: date
    """The first day on which these no longer counted."""
    days: set[int]


class Planned:
    """For anybody with training days. The present ones count from the day they were chosen."""

    training_days: set[int]
    earlier_days: list[Earlier]

    def days_on(self, day: date) -> set[int]:
        """The days of the week that were planned at that time."""
        return next((one.days for one in self.earlier_days if day < one.until), self.training_days)

    def trains_on(self, day: date) -> bool:
        return day.weekday() in self.days_on(day)


def change(connection: Connection, player, days: set[int]) -> None:
    """New training days from today on. The first change of a day keeps what counted until then,
    except on the day somebody joined, which has nothing before it."""
    today = player.today()
    connection.execute("select 1 from players where id = %s for update", [player.id])
    if player.joined() < today:
        connection.execute(
            "insert into earlier_training_days select id, %s, training_days from players "
            "where id = %s and training_days <> %s::smallint[] on conflict do nothing",
            [today, player.id, sorted(days)],
        )
    connection.execute(
        "update players set training_days = %s where id = %s", [sorted(days), player.id]
    )
