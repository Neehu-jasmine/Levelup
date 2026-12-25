-- The character who stands for the player around the game.
alter table players add column avatar text not null default 'headband'
  check (avatar in ('headband', 'headphones'));
