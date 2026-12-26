-- One war room per enemy nation, per server.
create table war_rooms (
    guild_id   bigint      not null references guilds on delete cascade,
    enemy_id   bigint      not null,
    channel_id bigint      not null unique,
    ended_at   timestamptz,          -- set when no war against this enemy is left
    primary key (guild_id, enemy_id)
);

alter table war_rooms enable row level security;
