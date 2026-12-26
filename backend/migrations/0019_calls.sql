-- Live calls with the mentor. Every one costs money by the minute, so they are counted.
create table calls (
  id uuid primary key default gen_random_uuid(),
  player_id uuid not null references players (id) on delete cascade,
  day date not null,
  started_at timestamptz not null,
  -- Set once the call's one address has been handed out.
  connected_at timestamptz,
  -- How many of the player's sentences were checked for signs of pain or distress.
  checked integer not null default 0
);
create index on calls (day, player_id);
