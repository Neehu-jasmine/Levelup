-- What the Scout found for a city. Kept for a few days, so one search serves everybody there.
create table scouts (
  id uuid primary key default gen_random_uuid(),
  player_id uuid references players (id) on delete set null,
  day date not null,
  city text not null,
  language text not null,
  started_at timestamptz not null,
  -- Where the answer is waiting at Sarvam.
  talk text,
  turn text,
  found jsonb
);
create index on scouts (city, language, started_at);
create index on scouts (day, player_id);

-- The real event a player is training for.
create table races (
  player_id uuid primary key references players (id) on delete cascade,
  name text not null,
  day date not null,
  area text not null,
  link text not null
);
