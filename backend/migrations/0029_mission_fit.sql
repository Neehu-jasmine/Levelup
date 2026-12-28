-- How hard each mission was built, so that the next one can follow from how it felt.
-- Null for missions from before this, which say nothing about the next one.
alter table missions add column rung smallint;
-- The rung that belonged to the player's own level on that day. A new level starts afresh.
alter table missions add column own_rung smallint;
-- True when the mission was easier than their level on purpose: a first day, or a way back.
alter table missions add column eased boolean not null default false;
-- True when something hurt during it. Then it is never a reason for more.
alter table missions add column hurt boolean not null default false;
