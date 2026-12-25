-- The weekly leaderboard. Only for players who ask for it, and under a made-up name.
create table board (
  player_id uuid primary key references players (id) on delete cascade,
  callsign text not null unique
);
create table board_weeks (
  player_id uuid not null references board (player_id) on delete cascade,
  monday date not null,
  damage integer not null,
  primary key (player_id, monday)
);
create index board_by_week on board_weeks (monday, damage desc);
