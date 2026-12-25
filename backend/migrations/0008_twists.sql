-- What today's excuses did to today's mission, and the mission as it was before them.
alter table missions add column twists text[] not null default '{}';
alter table missions add column full_plan jsonb;

alter table talks drop constraint talks_excuse_kind_check;
alter table talks add constraint talks_excuse_kind_check check (
  excuse_kind in ('later', 'no_time', 'no_mood', 'weather', 'no_equipment', 'no_space', 'other')
);
