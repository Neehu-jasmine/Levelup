-- Being a little tired is an excuse that a mentor may tease about, so it is remembered like the others.
alter table talks drop constraint talks_excuse_kind_check;
alter table talks add constraint talks_excuse_kind_check check (
  excuse_kind in ('later', 'no_time', 'no_mood', 'weather', 'no_equipment', 'no_space', 'tired', 'other')
);
