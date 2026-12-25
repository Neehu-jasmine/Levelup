-- One New Year promise for each player, in their own words. Anything about pain, illness or a hard
-- time is refused before it gets here.
create table promises (
  player_id uuid primary key references players (id) on delete cascade,
  words text not null,
  -- True for promises about weight or looks. The mentor may know there is one, never what it says.
  private boolean not null,
  by_date date,
  made_on date not null,
  -- The last report and the facts it was written from, so the same week is only written once.
  report text,
  report_facts text
);
