-- Habits as daily quests: when in the day they belong, a description, a picture and a reminder.
alter table habits
  add column part text not null default 'afternoon' check (part in ('morning', 'afternoon', 'evening')),
  -- Shown to the player, never to a mentor.
  add column note text not null default '',
  -- The picture of a habit of their own. The other kinds have a fixed one.
  add column icon text not null default 'star',
  add column remind_at time,
  -- A new time never brings back a reminder from earlier that day.
  add column remind_set_at timestamptz;
update habits set part = 'morning' where category in ('water', 'walking', 'stretching');
update habits set part = 'evening' where category in ('sleep', 'meditation');

-- Water, stretching and meditation can be a quest in the morning and another one in the evening.
-- What the app counts by itself is counted once.
drop index one_habit_of_a_kind;
create unique index one_counted_habit on habits (player_id, category)
  where archived_on is null and category in ('exercise', 'walking', 'sleep');
create unique index one_habit_in_a_part on habits (player_id, category, part)
  where archived_on is null and category <> 'custom';
