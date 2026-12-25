-- Gym check-in and check-out.

-- Where the player's own gym is. One place each, saved only when they ask for it.
create table gyms (
  player_id uuid primary key references players (id) on delete cascade,
  latitude double precision not null check (latitude between -90 and 90),
  longitude double precision not null check (longitude between -180 and 180),
  saved_at timestamptz not null
);

-- Handed out when the camera opens, so a photo belongs to that moment and is used once.
create table visit_tickets (
  player_id uuid primary key references players (id) on delete cascade,
  ticket uuid not null default gen_random_uuid(),
  made_at timestamptz not null
);

create table visits (
  id uuid primary key default gen_random_uuid(),
  player_id uuid not null references players (id) on delete cascade,
  for_date date not null,
  entered_at timestamptz not null,
  left_at timestamptz,
  -- done and short were checked out. unfinished never was.
  state text not null default 'open' check (state in ('open', 'done', 'short', 'unfinished')),
  -- Small JPEGs without any camera data. Emptied after 30 days.
  entry_photo bytea,
  exit_photo bytea,
  -- Fingerprints, to notice a photo that was used before. They cannot be turned back into one.
  entry_print bytea not null,
  exit_print bytea,
  -- Metres from the player's gym. The position itself is not kept.
  entry_metres integer,
  exit_metres integer,
  xp smallint not null default 0
);
create unique index one_open_visit on visits (player_id) where state = 'open';
create unique index one_visit_a_day on visits (player_id, for_date) where state = 'done';
create index visits_by_day on visits (player_id, for_date);
