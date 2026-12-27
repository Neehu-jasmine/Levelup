-- Set when the maker puts a message on the main page. Only ones that may be quoted can get there.
alter table feedback add column shown_at timestamptz check (shown_at is null or may_quote);
