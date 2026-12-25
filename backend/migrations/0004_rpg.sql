-- The days a player plans to train, Monday is 0. The rival only scores on these.
alter table players add column training_days smallint[] not null default '{0,1,2,3,4,5,6}';

-- What players told their mentor, so the mentor can remember it. Anything about pain, illness or
-- distress is never saved here: those days are only marked as rest.
create table talks (
  id bigint generated always as identity primary key,
  player_id uuid not null references players (id) on delete cascade,
  day date not null,
  said text not null,
  reply text not null,
  intent text not null check (intent in ('excuse', 'doubt', 'win', 'accept', 'talk')),
  excuse_kind text check (excuse_kind in ('later', 'no_time', 'no_mood', 'other')),
  -- The comedy topics and titles used, so the next roast can pick others.
  used text[] not null default '{}',
  created_at timestamptz not null default now()
);
create index talks_player on talks (player_id, id desc);

-- Three easy missions after four or more days away.
create table comebacks (
  player_id uuid not null references players (id) on delete cascade,
  started_on date not null,
  finished_on date,
  primary key (player_id, started_on)
);
alter table missions add column comeback_on date;
-- Set once the mentor has reacted to a finished mission, so each win is celebrated once.
alter table missions add column celebrated_at timestamptz;

-- XP from challenges and comebacks. The key stops any reason from paying twice.
create table bonus_xp (
  player_id uuid not null references players (id) on delete cascade,
  reason text not null,
  amount integer not null check (amount > 0),
  created_at timestamptz not null default now(),
  primary key (player_id, reason)
);

create table badges (
  player_id uuid not null references players (id) on delete cascade,
  badge text not null,
  earned_on date not null,
  primary key (player_id, badge)
);

-- One player can be signed in on several devices. Only the hash of each token is kept.
create table sessions (
  token_hash text primary key,
  player_id uuid not null references players (id) on delete cascade,
  created_at timestamptz not null default now()
);
create index sessions_player on sessions (player_id);
insert into sessions (token_hash, player_id, created_at)
  select session_hash, id, created_at from players;
alter table players drop column session_hash;

-- Optional: a login name and password, for playing on another device.
create table logins (
  player_id uuid primary key references players (id) on delete cascade,
  name text not null unique,
  password_hash text not null
);
create table login_failures (
  name text not null,
  at timestamptz not null default now()
);
create index login_failures_name on login_failures (name, at);
