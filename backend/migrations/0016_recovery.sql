-- Recovery: how somebody slept and feels, for their own plan only. Nothing here is a medical
-- measurement, and nobody but the player ever sees it.
create table nights (
  player_id uuid not null references players (id) on delete cascade,
  -- The day they woke up on.
  day date not null,
  source text not null check (source in ('phone', 'typed')),
  minutes smallint not null check (minutes between 0 and 960),
  updated_at timestamptz not null,
  primary key (player_id, day, source)
);

create table check_ins (
  player_id uuid not null references players (id) on delete cascade,
  day date not null,
  fatigue smallint not null check (fatigue between 1 and 5),
  -- Such as {"legs": 1, "back": 2}: 1 is a little sore, 2 is very sore.
  sore jsonb not null default '{}',
  updated_at timestamptz not null,
  primary key (player_id, day)
);

-- Set once the player has seen the welcome back, so it opens by itself only once.
alter table comebacks add column seen_at timestamptz;
