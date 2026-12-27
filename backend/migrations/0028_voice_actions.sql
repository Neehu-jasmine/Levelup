-- What a mentor offered after noticing a pattern, once the player has said yes or no to it.
create table offers (
  player_id uuid not null references players (id) on delete cascade,
  key text not null,
  accepted boolean not null,
  answered_on date not null,
  primary key (player_id, key)
);
-- The last habit that was changed by voice, so that "no, that's wrong" can put it back.
create table voice_changes (
  player_id uuid primary key references players (id) on delete cascade,
  habit_id uuid not null references habits (id) on delete cascade,
  day date not null,
  before integer not null check (before >= 0),
  made_at timestamptz not null
);
