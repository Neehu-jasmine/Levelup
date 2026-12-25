-- The Dream Wall: pictures of things a player wants to do, and why, in their own words.
-- Pictures live here because the free host clears its disk at every restart. The browser shrinks
-- them first, and only the player who pinned one can open it.
create table dreams (
  id uuid primary key default gen_random_uuid(),
  player_id uuid not null references players (id) on delete cascade,
  words text not null,
  why text not null default '',
  picture bytea not null,
  made_on date not null,
  created_at timestamptz not null default now()
);
create index dreams_player on dreams (player_id, created_at);
