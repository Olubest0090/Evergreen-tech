-- Recruiting settings, and who holds recruit roles.
create table recruit_settings (
    guild_id       bigint  primary key references guilds on delete cascade,
    member_role_id bigint  not null,
    senior_role_id bigint,
    senior_cities  integer not null default 20 check (senior_cities > 0),
    welcome        text    not null
);

create table recruits (
    guild_id  bigint not null references guilds on delete cascade,
    user_id   bigint not null,
    nation_id bigint not null,
    primary key (guild_id, user_id)
);

alter table recruit_settings enable row level security;
alter table recruits         enable row level security;
