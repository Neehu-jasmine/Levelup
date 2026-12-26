-- The Guild Hall: small private squads. Nobody can be found; the code is the only way in.
create table guilds (
  id uuid primary key default gen_random_uuid(),
  name text not null check (length(name) between 2 and 24),
  code text not null unique,
  -- Workouts a week that everyone is asked to add to the shared goal.
  pace smallint not null default 3 check (pace between 1 and 6),
  created_at timestamptz not null default now()
);

-- One squad each. Whoever has been in it longest looks after it.
create table guild_members (
  player_id uuid primary key references players (id) on delete cascade,
  guild_id uuid not null references guilds (id) on delete cascade,
  -- What the others know this member by, so that no player id leaves the server.
  member uuid not null unique default gen_random_uuid(),
  -- The order of coming, also when two come at the same moment.
  place bigint generated always as identity,
  -- Only training after this moment counts for the squad.
  joined_at timestamptz not null,
  share_training boolean not null,
  share_level boolean not null,
  share_steps boolean not null,
  -- Wins up to this moment have been celebrated.
  seen_at timestamptz not null
);
create index guild_members_by_guild on guild_members (guild_id, place);

-- What a squad won, so that a win stays a win whoever leaves later.
create table guild_wins (
  guild_id uuid not null references guilds (id) on delete cascade,
  monday date not null,
  kind text not null check (kind in ('boss', 'workouts', 'minutes', 'steps')),
  won_at timestamptz not null,
  primary key (guild_id, monday, kind)
);
