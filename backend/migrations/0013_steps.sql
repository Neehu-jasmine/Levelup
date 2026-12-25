-- Steps. Each source keeps its own number for a day, and the biggest one counts, because a phone and
-- the walk counter often see the same steps.
create table steps (
  player_id uuid not null references players (id) on delete cascade,
  day date not null,
  source text not null check (source in ('phone', 'walk', 'typed')),
  count integer not null check (count between 0 and 60000),
  updated_at timestamptz not null,
  primary key (player_id, day, source)
);

-- A goal counts from its day on, so changing it never rewrites the past.
create table step_goals (
  player_id uuid not null references players (id) on delete cascade,
  from_day date not null,
  goal integer not null check (goal between 2000 and 30000),
  primary key (player_id, from_day)
);

-- A walk counted live by the phone's motion sensor while the page is open.
create table walks (
  id uuid primary key default gen_random_uuid(),
  player_id uuid not null references players (id) on delete cascade,
  for_date date not null,
  started_at timestamptz not null,
  finished_at timestamptz,
  count integer not null default 0
);
create index walks_by_day on walks (player_id, for_date);

-- The Android app of one player. Its token can only send steps, nothing else.
create table step_links (
  player_id uuid primary key references players (id) on delete cascade,
  code_hash text unique,
  code_expires timestamptz,
  token_hash text unique,
  linked_at timestamptz,
  last_sync timestamptz,
  problem text
);
