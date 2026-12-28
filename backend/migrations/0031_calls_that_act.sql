-- What the mentor looked up and changed during a live call.
alter table calls
  -- Requests that Sarvam's agent made for this call.
  add column asked integer not null default 0,
  -- The offer the mentor was told about, so that a yes to something else never accepts it.
  add column offered text,
  -- What was changed, for the call screen: [{"text": …, "action": …}].
  add column changes jsonb not null default '[]';
