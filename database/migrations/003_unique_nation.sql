-- One Discord user per nation.
drop index members_nation_idx;
create unique index members_nation_key on members (nation_id);
