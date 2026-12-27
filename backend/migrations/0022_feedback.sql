-- What players write about LEVELUP itself. Deleting a character deletes it too.
create table feedback (
  id uuid primary key default gen_random_uuid(),
  player_id uuid not null references players (id) on delete cascade,
  about text not null check (about in ('like', 'problem', 'idea')),
  words text not null check (length(words) between 1 and 1000),
  -- The player agreed that it may be shown in public, with their nickname.
  may_quote boolean not null,
  sent_at timestamptz not null
);
create index on feedback (player_id, sent_at);
