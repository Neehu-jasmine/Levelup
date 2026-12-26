-- What the mentor and the player are in the middle of saying during a workout: a change to the log
-- that still needs a yes, and the last few things said. Emptied when the workout ends.
alter table workouts add column live jsonb not null default '{}';

-- Spoken orders during workouts, counted apart from conversations because a workout needs many.
create table live_turns (
  player_id uuid not null references players (id) on delete cascade,
  day date not null,
  turns integer not null,
  primary key (player_id, day)
);
