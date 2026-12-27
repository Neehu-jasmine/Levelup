-- Achievement cards. The key allows each one only once, whatever is asked twice or at the same time.
create table achievements (
  player_id uuid not null references players (id) on delete cascade,
  line text not null,
  milestone smallint not null check (milestone > 0),
  reached_on date not null,
  -- All the XP they had when it was unlocked, so a card keeps the level of that day.
  xp integer not null check (xp >= 0),
  created_at timestamptz not null default now(),
  -- Set once the player has watched it being unlocked.
  seen_at timestamptz,
  primary key (player_id, line, milestone)
);
