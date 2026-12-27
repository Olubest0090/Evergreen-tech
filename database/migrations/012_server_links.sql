-- A main server may link one milcom server to its alliance.
create table server_links (
    main_guild_id   bigint      primary key references guilds (guild_id) on delete cascade,
    milcom_guild_id bigint      unique,
    code_hash       text,
    code_expires_at timestamptz
);

alter table server_links enable row level security;
