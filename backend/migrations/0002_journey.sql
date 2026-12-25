-- The first four days, Day 0 to Day 3. Later missions have no journey day.
alter table missions add column journey_day smallint check (journey_day between 0 and 3);

-- One row for each journey mission a player has finished. The key stops any from paying twice.
create table journey_rewards (
  player_id uuid not null references players (id) on delete cascade,
  day smallint not null check (day between 0 and 3),
  mission text not null,
  amount integer not null check (amount > 0),
  created_at timestamptz not null default now(),
  primary key (player_id, day, mission)
);
