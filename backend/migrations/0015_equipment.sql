-- The equipment where a player trains. Null until they tick it: then a gym has everything, and a
-- home has what the fitness questions say.
alter table fitness_profiles add column stations text[];
-- What is taken right now, with the time each piece was marked. Forgotten after a while.
alter table fitness_profiles add column busy jsonb not null default '{}';
