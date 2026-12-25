-- Free turns for visitors who have not made a character. The visitor is a scrambled address that
-- means nothing after a restart, and old rows are deleted the next day.
create table guest_turns (
  day date not null,
  visitor text not null,
  turns integer not null default 0,
  primary key (day, visitor)
);

-- Workout instructions, spoken once by Sarvam and then kept.
create table coach_audio (
  universe text not null,
  language text not null,
  words text not null,
  audio bytea not null,
  primary key (universe, language, words)
);
