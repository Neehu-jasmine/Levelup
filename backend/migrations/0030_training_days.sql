-- The training days a player had before they changed them. They counted for every day before
-- until_day, so a new plan never rewrites past streaks or rival points. Players without rows have
-- had their present days all along.
create table earlier_training_days (
  player_id uuid not null references players (id) on delete cascade,
  until_day date not null,
  days smallint[] not null,
  primary key (player_id, until_day)
);
