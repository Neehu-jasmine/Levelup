-- What a player told us so their gym plan fits them. Apart from the profile, like sore places,
-- because it is health information. Deleted with the character.
create table fitness_profiles (
  player_id uuid primary key references players (id) on delete cascade,
  age smallint not null check (age between 13 and 100),
  weight_kg numeric(4, 1) check (weight_kg between 25 and 300),
  focus text not null check (focus in ('muscle', 'fat_loss', 'strength', 'endurance', 'general')),
  lifted text not null check (lifted in ('never', 'some', 'years')),
  place text not null check (place in ('gym', 'home')),
  equipment text[] not null default '{}',
  targets text[] not null default '{}',
  split text not null check (split in ('auto', 'full_body', 'upper_lower', 'push_pull_legs')),
  minutes smallint not null,
  -- When the first plan was made, so days before it are never counted as skipped.
  made_on date not null
);

-- The days of the plan, in the order they are trained.
create table workout_plans (
  player_id uuid primary key references players (id) on delete cascade,
  days jsonb not null,
  -- True once the player has changed it by hand. New answers then no longer replace it silently.
  edited boolean not null default false
);

create table workouts (
  id uuid primary key default gen_random_uuid(),
  player_id uuid not null references players (id) on delete cascade,
  for_date date not null,
  day_key text not null,
  name text not null,
  -- The exercises as they were suggested when the workout began.
  exercises jsonb not null,
  started_at timestamptz not null,
  finished_at timestamptz,
  active_seconds integer,
  effort smallint check (effort between 1 and 5),
  -- True when at least half the sets were really logged.
  earned_point boolean not null default false,
  xp integer not null default 0,
  records text[] not null default '{}'
);
create index workouts_player on workouts (player_id, for_date);
create unique index one_open_workout on workouts (player_id) where finished_at is null;

create table workout_sets (
  workout_id uuid not null references workouts (id) on delete cascade,
  exercise text not null,
  number smallint not null check (number between 1 and 12),
  -- Seconds for exercises that are held.
  reps smallint not null check (reps between 1 and 600),
  weight_kg numeric(5, 2) not null default 0 check (weight_kg between 0 and 500),
  logged_at timestamptz not null,
  primary key (workout_id, exercise, number)
);

-- Everything that counts as training on a day: a finished mission or a finished gym workout.
create view training as
  select player_id, for_date, category, active_seconds, effort, earned_point, completed_at
    from missions where completed_at is not null
  union all
  select player_id, for_date, 'gym', active_seconds, effort, earned_point, finished_at
    from workouts where finished_at is not null;
