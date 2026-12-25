-- Coalition lists and Do-Not-Raid settings, per server.
create table coalition_alliances (
    guild_id      bigint not null references guilds on delete cascade,
    alliance_id   bigint not null,
    alliance_name text   not null,
    bloc_type     text   not null
        check (bloc_type in ('ALLIES', 'EXTENSION', 'DNR', 'DNR_MEMBERS', 'ENEMIES')),
    primary key (guild_id, alliance_id, bloc_type)
);

create table dnr_settings (
    guild_id bigint  primary key references guilds on delete cascade,
    top_x    integer not null default 0 check (top_x between 0 and 100)
);

alter table coalition_alliances enable row level security;
alter table dnr_settings        enable row level security;
