-- Interview ticket settings, one row per server.
create table ticket_settings (
    guild_id      bigint primary key references guilds on delete cascade,
    staff_role_id bigint not null,
    category_id   bigint not null,
    welcome       text   not null
);

alter table ticket_settings enable row level security;
