-- Optional features a server has switched on.
create table guild_features (
    guild_id bigint not null references guilds on delete cascade,
    feature  text   not null check (feature in ('counter_dms')),
    primary key (guild_id, feature)
);

alter table guild_features enable row level security;
