-- The portraits under "Meet the developers" on the main page. They are kept here, and never in the
-- public repository, so the people in them can take them away again.
create table developer_photos (
  developer text primary key,
  picture bytea not null,
  updated_at timestamptz not null default now()
);
