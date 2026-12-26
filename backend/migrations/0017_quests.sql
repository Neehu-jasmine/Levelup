-- The Quest Board. What was won is already in bonus_xp, where one reason can pay only once.
alter table players add column quests_seen_at timestamptz not null default now();
-- What fills the air on the player's own training ground, unlocked with quest stars.
alter table players add column effect text not null default 'none'
  check (effect in ('none', 'fireflies', 'petals', 'embers', 'aurora'));
