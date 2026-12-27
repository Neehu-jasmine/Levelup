-- Habits. What counts for exercise, walking and sleep is read from workouts, counted steps and the
-- Recovery Lab, so only the other kinds have rows in habit_logs.
create table habits (
  id uuid primary key default gen_random_uuid(),
  player_id uuid not null references players (id) on delete cascade,
  category text not null check (
    category in ('exercise', 'walking', 'water', 'sleep', 'stretching', 'meditation', 'custom')
  ),
  -- Only for a habit of their own. Shown to the player, never to a mentor.
  name text check ((name is not null) = (category = 'custom')),
  created_on date not null,
  created_at timestamptz not null default now(),
  -- Removing a habit keeps what was done.
  archived_on date
);
create index habits_by_player on habits (player_id);
create unique index one_habit_of_a_kind on habits (player_id, category)
  where archived_on is null and category <> 'custom';

-- A plan counts from its day on, so changing it never rewrites the past.
create table habit_schedules (
  habit_id uuid not null references habits (id) on delete cascade,
  from_day date not null,
  -- Either the days of the week, Monday is 0, or how many times a week.
  days smallint[],
  times smallint check (times between 1 and 7),
  target integer not null check (target > 0),
  primary key (habit_id, from_day),
  check ((days is null) <> (times is null))
);

create table habit_logs (
  habit_id uuid not null references habits (id) on delete cascade,
  day date not null,
  amount integer not null check (amount >= 0),
  updated_at timestamptz not null,
  primary key (habit_id, day)
);

-- How the mentor speaks: always teasing, always cheering, or whichever fits the day.
alter table players add column motivation text not null default 'roast'
  check (motivation in ('roast', 'cheer', 'surprise'));

-- Set when the player brings the full mission back, so a tired day does not shorten it again.
alter table missions add column kept_full boolean not null default false;
