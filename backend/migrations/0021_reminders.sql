-- The key that proves to phones' push services that a notification comes from this app.
create table push_keys (
  only_one boolean primary key default true check (only_one),
  private_key text not null
);

create table reminders (
  player_id uuid primary key references players (id) on delete cascade,
  is_on boolean not null,
  -- The hour of the first one, in the player's own time zone.
  hour smallint not null check (hour between 6 and 20),
  changed_at timestamptz not null,
  -- Set by the goodbye after a long silence. Opening the app clears it and counts from that day.
  gave_up_at timestamptz,
  counts_from date
);

create table push_devices (
  endpoint text primary key,
  player_id uuid not null references players (id) on delete cascade,
  p256dh text not null,
  auth text not null,
  added_at timestamptz not null
);
create index on push_devices (player_id);

-- Written before a notification leaves, so nobody gets the same one twice.
create table reminders_sent (
  player_id uuid not null references players (id) on delete cascade,
  day date not null,
  slot text not null,
  sent_at timestamptz not null,
  primary key (player_id, day, slot)
);
