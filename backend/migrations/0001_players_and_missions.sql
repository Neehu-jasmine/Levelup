create table players (
  id uuid primary key default gen_random_uuid(),
  session_hash text not null unique,
  nickname text not null,
  universe text not null,
  language text not null,
  roast_level smallint not null check (roast_level between 1 and 4),
  goal text not null,
  dream text not null default '',
  fitness_level text not null,
  session_minutes smallint not null,
  age_band text not null check (age_band in ('teen', 'adult')),
  timezone text not null,
  created_at timestamptz not null default now(),
  -- The strongest roasts are for adults only, whatever the app above asks for.
  check (age_band = 'adult' or roast_level < 4)
);

-- Kept apart from the profile because it is health information.
create table player_limits (
  player_id uuid not null references players (id) on delete cascade,
  area text not null,
  primary key (player_id, area)
);

create table missions (
  id uuid primary key default gen_random_uuid(),
  player_id uuid not null references players (id) on delete cascade,
  for_date date not null,
  category text not null,
  title text not null,
  briefing text not null,
  plan jsonb not null,
  created_at timestamptz not null default now(),
  started_at timestamptz,
  completed_at timestamptz,
  active_seconds integer,
  -- True when at least half was trained, so skipping to the end cannot beat the rival.
  earned_point boolean not null default false,
  effort smallint check (effort between 1 and 5),
  unique (player_id, for_date)
);

-- XP is only ever added here. A mission can pay once, however often the button is pressed.
create table xp_ledger (
  id bigint generated always as identity primary key,
  player_id uuid not null references players (id) on delete cascade,
  mission_id uuid not null unique references missions (id) on delete cascade,
  amount integer not null check (amount >= 0),
  created_at timestamptz not null default now()
);
create index xp_ledger_player on xp_ledger (player_id);

-- Days the mentor told someone to rest. Kept without the reason, and never counted against them.
create table rest_days (
  player_id uuid not null references players (id) on delete cascade,
  day date not null,
  primary key (player_id, day)
);

-- Counts conversations so nobody can drain the Sarvam credits.
create table daily_turns (
  player_id uuid not null references players (id) on delete cascade,
  day date not null,
  turns integer not null default 0,
  primary key (player_id, day)
);
create index daily_turns_day on daily_turns (day);
