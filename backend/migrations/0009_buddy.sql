-- The character who shows the exercises. New players start with the one who looks most like their avatar.
alter table players add column buddy text not null default 'kai'
  check (buddy in ('kai', 'hana', 'aira', 'ryo'));
update players set buddy = 'hana' where avatar = 'headphones';
