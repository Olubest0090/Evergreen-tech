-- =====================================================================
-- 001_core.sql : shared tables every feature builds on
-- Run once on a NEW Supabase project.
-- =====================================================================
begin;

-- Politics & War alliances known to the bot
create table alliances (
    alliance_id bigint      primary key,          -- P&W alliance id
    name        text        not null,
    created_at  timestamptz not null default now()
);

-- Discord servers the bot has joined
create table guilds (
    guild_id   bigint      primary key,
    name       text        not null,
    created_at timestamptz not null default now()
);

-- Which alliances each server manages (main + extensions)
create table guild_alliances (
    guild_id    bigint  not null references guilds    on delete cascade,
    alliance_id bigint  not null references alliances on delete restrict,
    is_primary  boolean not null default false,
    primary key (guild_id, alliance_id)
);
create unique index guild_alliances_one_primary
    on guild_alliances (guild_id) where is_primary;

-- Secrets, encrypted by the bot before saving.
-- Keyed by server AND alliance, so one server can never use another's key.
create table alliance_credentials (
    guild_id           bigint      not null,
    alliance_id        bigint      not null,
    api_key_enc        text        not null,
    login_email_enc    text,
    login_password_enc text,
    updated_at         timestamptz not null default now(),
    primary key (guild_id, alliance_id),
    foreign key (guild_id, alliance_id)
        references guild_alliances on delete cascade
);

-- One row per channel purpose, e.g. 'defense_alerts'
create table guild_channels (
    guild_id   bigint not null references guilds on delete cascade,
    purpose    text   not null,
    channel_id bigint not null,
    primary key (guild_id, purpose)
);

-- Government roles
create table guild_roles (
    guild_id  bigint not null references guilds on delete cascade,
    role_type text   not null check (role_type in ('MA', 'EA', 'FA', 'IA')),
    role_id   bigint not null,
    primary key (guild_id, role_type)
);

-- Discord user to P&W nation
create table members (
    discord_user_id bigint      primary key,
    nation_id       bigint      not null,
    linked_at       timestamptz not null default now()
);
create index members_nation_idx on members (nation_id);

-- Only the service key may read or write
alter table alliances            enable row level security;
alter table guilds               enable row level security;
alter table guild_alliances      enable row level security;
alter table alliance_credentials enable row level security;
alter table guild_channels       enable row level security;
alter table guild_roles          enable row level security;
alter table members              enable row level security;

commit;
